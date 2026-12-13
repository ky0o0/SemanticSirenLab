package lab;
import javax.sound.sampled.*;
import java.io.*;
import java.nio.file.*;
import java.time.*;
import java.util.*;
import java.util.concurrent.atomic.*;
/** Recorded-file or explicitly user-started microphone; YAMNet only, never extraction. */
final class DetectionEngine implements AutoCloseable {
    interface Listener{void score(WarningBackend.Score score,double inputSeconds);void status(String text);void finished(String text);default void inputLevel(InputLevel.Sample sample){}default void prepared()throws Exception{}}
    private final Path root;private final Listener listener;private final DetectorService models;private final AtomicBoolean running=new AtomicBoolean();private final Object gateLock=new Object();
    private volatile WarningBackend backend;private volatile AudioInputStream stream;private volatile TargetDataLine capture;private volatile long suppressedUntil;private volatile boolean cueActive;private Thread thread;private volatile boolean microphone;private volatile String cleanupWarning="";
    DetectionEngine(Path root,Listener listener){this(root,listener,null);}
    DetectionEngine(Path root,Listener listener,DetectorService models){this.root=root;this.listener=listener;this.models=models;}
    void start(Path file,AudioEngine.Device mic,boolean explicitMicrophone){
        if(file==null&&!explicitMicrophone)throw new IllegalStateException("Microphone requires explicit user action");
        if(!running.compareAndSet(false,true))throw new IllegalStateException("Detection already running");microphone=file==null;cleanupWarning="";
        maskedFrames=rebuildFrames=0;remainingContext=0;
        thread=new Thread(()->run(file,mic),"warning-input");thread.setDaemon(true);thread.start();
    }
    boolean running(){return running.get();}boolean microphone(){return microphone;}
    private volatile long maskedFrames, rebuildFrames;
    private int remainingContext;
    // Count real discarded and fresh re-priming frames separately. A short read
    // that straddles the end of a mask cannot be assumed echo-free.
    void accountCapture(boolean blocked,int frames){
        if(blocked){maskedFrames+=frames;remainingContext=WarningBackend.WINDOW;}
        else if(remainingContext>0){
            int n=Math.min(remainingContext,frames);
            remainingContext-=n;
            rebuildFrames+=n;
        }
    }
    long maskedFrames(){return maskedFrames;}
    long rebuildFrames(){return rebuildFrames;}
    boolean echoSuppressed(){return microphone&&(cueActive||System.nanoTime()<suppressedUntil);}
    void cueStarted(){synchronized(gateLock){if(microphone){cueActive=true;remainingContext=WarningBackend.WINDOW;WarningBackend b=backend;if(b!=null)b.enabled(false);}}}
    void cueEnded(){synchronized(gateLock){if(microphone){suppressedUntil=System.nanoTime()+350_000_000L;cueActive=false;}}}
    private void run(Path file,AudioEngine.Device mic){String finish="检测结束；恢复音乐音量";boolean blocked=false;Path directory=null;
        try{
            listener.status(DetectorBackend.label()+" · loading classifier (not extraction)…");WarningBackend created=new WarningBackend(root,()->!running.get(),true,models);backend=created;if(!running.get())return;
            int channels=2;
            if(file!=null){AudioInputStream raw=AudioSystem.getAudioInputStream(file.toFile());try{stream=AudioSystem.getAudioInputStream(AudioEngine.STEREO,raw);}catch(Exception e){raw.close();throw e;}}
            else{
                if(mic==null)throw new IOException("没有选择麦克风");TargetDataLine chosen=null;
                for(float rate:new float[]{44100,48000}){for(int ch:new int[]{1,2}){AudioFormat fmt=new AudioFormat(rate,16,ch,true,false);Mixer mixer=AudioSystem.getMixer(mic.info());DataLine.Info info=new DataLine.Info(TargetDataLine.class,fmt);if(!mixer.isLineSupported(info))continue;TargetDataLine candidate=(TargetDataLine)mixer.getLine(info);try{candidate.open(fmt,(int)(rate*.1)*ch*2);chosen=candidate;channels=ch;break;}catch(Exception e){candidate.close();}}if(chosen!=null)break;}
                if(chosen==null)throw new IOException("麦克风不支持44.1/48kHz PCM");capture=chosen;AudioInputStream nativeInput=new AudioInputStream(chosen);try{stream=AudioSystem.getAudioInputStream(new AudioFormat(44100,16,channels,true,false),nativeInput);}catch(Exception e){nativeInput.close();throw e;}chosen.start();
            }
            String sourceSha=file==null?"":fileSha(file);
            listener.status(microphone?"麦克风检测（不保存录音）；提示期间屏蔽并重新收集上下文":"文件按实时时钟输入；未自动播放文件");
            int frames=882;byte[] raw=new byte[frames*channels*2];float[] stereo=new float[frames*2];long total=0,padding=0,origin=0;
            BufferedWriter csv=null,clock=null;long delivered=0,ticks=0,lateTicks=0;double maxLate=0,maxRead=0,maxDispatch=0,previousClockWrite=0;
            if(!microphone){directory=root.resolve("experiments/detection").resolve(Instant.now().toString().replace(':','-'));Files.createDirectories(directory);Files.writeString(directory.resolve("research-policy.json"),Json.stringify(Map.of("public_export_allowed",false,"reason","User file classification stays local by default")));csv=Files.newBufferedWriter(directory.resolve("scores.csv"));csv.write("input_end_frame,input_seconds,siren_score,horn_score,model_ms,resample_ms,resample_scale,cpu_one_core_pct,rss_bytes,software_window_ms,skipped_windows,real_input_end_frame,artificial_context_padding_frames,context_due_elapsed_ms,backend_received_elapsed_ms,engine_dispatched_elapsed_ms,file_result_lag_ms,result_poll_delay_ms\n");}
            try{
                if(directory!=null){clock=Files.newBufferedWriter(directory.resolve("input-clock.csv"));clock.write("input_end_frame,planned_end_elapsed_ms,arrival_elapsed_ms,late_ms,read_ms,offer_ms,result_dispatch_and_score_log_ms,previous_clock_write_ms\n");Files.writeString(directory.resolve("runtime.json"),Json.pretty(Map.of("backend",DetectorBackend.label(),"java_runtime",System.getProperty("java.runtime.version"),"retained_results_capacity",64,"input_queue_capacity",1,"timing_scope","Chunk-end paced software file clock; model result lag excludes GUI/physical sound. Padded contexts have no natural due time","source_file_sha256",sourceSha,"wait_implementation","LockSupport.parkNanos, monotonic deadline loop, <=20ms cancellation slices")));}
                listener.prepared();if(!running.get())return;origin=System.nanoTime();
                while(running.get()){
                    long readStart=System.nanoTime();
                    int used=0;while(used<raw.length&&running.get()){int n=stream.read(raw,used,raw.length-used);if(n<0)break;if(n==0)throw new IOException("Audio source returned zero bytes");used+=n;}
                    if(used==0||!running.get())break;int valid=used/(channels*2);AudioEngine.decodeInto(raw,channels,valid,stereo,0);
                    double readMs=(System.nanoTime()-readStart)/1e6;long planned=origin+(long)((total+valid)*1e9/44100);if(!microphone)PacedClock.await(planned,running::get);if(!running.get())break;long arrival=System.nanoTime();double late=Math.max(0,arrival-planned)/1e6;maxRead=Math.max(maxRead,readMs);maxLate=Math.max(maxLate,late);if(late>20)lateTicks++;ticks++;
                    if(!microphone&&late>WarningBackend.HOP*1000./44100){if(clock!=null)clock.write((total+valid)+","+((planned-origin)/1e6)+","+((arrival-origin)/1e6)+","+late+","+readMs+",0,0,"+previousClockWrite+"\n");throw new IOException("Recorded-file clock missed one480ms hop; stopped before offering stale input");}
                    long offerStart=System.nanoTime();boolean suppress;
                    // Cue callbacks may both occur while a device read blocks. Reconcile
                    // actual backend state on EVERY read, not only a local flag edge.
                    // Hold the same lock through offer so cueStarted cannot be undone
                    // by a stale enable decision from the capture thread.
                    synchronized(gateLock){suppress=microphone&&(cueActive||readStart<suppressedUntil);
                        if(microphone)accountCapture(suppress,valid);
                        created.enabled(!suppress);if(!suppress)created.offer(stereo,0,valid,total);}
                    double offerMs=(System.nanoTime()-offerStart)/1e6;
                    if(suppress!=blocked){blocked=suppress;listener.status(suppress?"提示音回声屏蔽；此时存在检测盲区":"重新收集约975ms上下文");}
                    listener.inputLevel(InputLevel.measure(stereo,valid,total+valid,suppress));total+=valid;
                    long dispatchStart=System.nanoTime();delivered+=deliver(created,csv,total,origin);double dispatchMs=(System.nanoTime()-dispatchStart)/1e6;maxDispatch=Math.max(maxDispatch,dispatchMs);
                    if(created.error()!=null)throw new IOException(created.error());
                    if(clock!=null){long writeStart=System.nanoTime();clock.write(total+","+((planned-origin)/1e6)+","+((arrival-origin)/1e6)+","+late+","+readMs+","+offerMs+","+dispatchMs+","+previousClockWrite+"\n");if(ticks%50==0)clock.flush();previousClockWrite=(System.nanoTime()-writeStart)/1e6;}
                    if(microphone&&capture!=null&&capture.available()>capture.getBufferSize()*.85)throw new IOException("Microphone backlog; detection stopped safely");
                    if(used<raw.length)break;
                }
                if(!microphone&&running.get()&&total>0){
                    long finalEnd=total<=WarningBackend.WINDOW?WarningBackend.WINDOW:WarningBackend.WINDOW+((total-WarningBackend.WINDOW+WarningBackend.HOP-1)/WarningBackend.HOP)*WarningBackend.HOP;
                    padding=finalEnd-total;if(padding>0){listener.status("文件尾人工补零上下文："+padding+"帧；不是录音或声学延迟");created.offer(new float[(int)padding*2],0,(int)padding,total);finish="检测结束；恢复音乐（人工补零上下文"+padding+"帧）";}
                }
                long until=System.nanoTime()+3_000_000_000L;while(running.get()&&created.completed()+created.skipped()<created.offered()&&System.nanoTime()<until){delivered+=deliver(created,csv,total,origin);PacedClock.await(System.nanoTime()+10_000_000L,running::get);}
                if(running.get()&&created.error()!=null)throw new IOException(created.error());
                if(running.get()&&created.completed()+created.skipped()<created.offered())throw new IOException("文件尾窗口等待超时；结果不完整");
                delivered+=deliver(created,csv,total,origin);
                if(directory!=null){Map<String,Object> summary=new LinkedHashMap<>();summary.put("kind","actual YAMNet recorded-file detection");summary.put("complete",running.get());summary.put("stopped_by_user",!running.get());summary.put("source_file_sha256",sourceSha);summary.put("observed_score_rows",delivered);summary.put("input_frames",total);summary.put("artificial_tail_padding_frames",padding);summary.put("context_end_frames",total+padding);summary.put("padding_scope","Artificial file-only zero context; not recorded audio. CSV input_end_frame is context end; real_input_end_frame excludes padding.");summary.put("windows_offered",created.offered());summary.put("windows_completed",created.completed());summary.put("windows_skipped",created.skipped());summary.put("physical_microphone_opened",false);summary.put("input_audio_played",false);summary.put("has_extraction_output",false);Files.writeString(directory.resolve("summary.json"),Json.pretty(summary));}
                if(created.skipped()>0)finish+="；警告：跳过"+created.skipped()+"个上下文，结果不完整";
            }finally{if(csv!=null)csv.close();if(clock!=null)clock.close();if(directory!=null){Map<String,Object> delivery=new LinkedHashMap<>();delivery.put("results_delivered",delivered);delivery.put("backend_completed",created.completed());delivery.put("all_completed_results_delivered",delivered==created.completed());delivery.put("input_ticks",ticks);delivery.put("input_ticks_late_over_20ms",lateTicks);delivery.put("maximum_input_late_ms",maxLate);delivery.put("maximum_read_decode_ms",maxRead);delivery.put("maximum_result_dispatch_and_score_log_ms",maxDispatch);Files.writeString(directory.resolve("delivery.json"),Json.pretty(delivery));}}
        }catch(Exception e){if(running.get()){finish="检测错误，恢复音乐："+Ui.publicText(e.toString());if(directory!=null)try{Files.writeString(directory.resolve("failure.json"),Json.pretty(Map.of("complete",false,"failure",Ui.publicText(e.toString()),"physical_microphone_opened",false)));}catch(IOException ignored){}}}
        finally{running.set(false);closeResources();listener.finished(finish+(microphone?String.format(Locale.ROOT," · masked %.1f ms / rebuilding %.1f ms",maskedFrames/44.1,rebuildFrames/44.1):"")+(cleanupWarning.isEmpty()?"":" · "+cleanupWarning));}
    }
    private long deliver(WarningBackend created,BufferedWriter csv,long total,long origin)throws IOException{long count=0;WarningBackend.Score score;while((score=created.pollResult())!=null){long dispatch=System.nanoTime();listener.score(score,total/44100.);if(csv!=null)write(csv,score,total,origin,dispatch);count++;}return count;}
    private static String fileSha(Path file)throws Exception{var digest=java.security.MessageDigest.getInstance("SHA-256");try(InputStream in=Files.newInputStream(file)){byte[] block=new byte[65536];int n;while((n=in.read(block))>=0){if(n>0)digest.update(block,0,n);}}return HexFormat.of().formatHex(digest.digest());}
    private static void write(BufferedWriter csv,WarningBackend.Score s,long realFrames,long origin,long dispatch)throws IOException{
        csv.write(String.format(Locale.ROOT,"%d,%.6f,%.9f,%.9f,%.6f,%.6f,%.8f,%.5f,%.0f,%.6f,%d,%d,%d,",s.inputEndFrame(),s.inputEndFrame()/44100.,s.siren(),s.horn(),s.modelMs(),s.resampleMs(),s.resampleScale(),s.cpuPercent(),s.rssBytes(),s.softwareWindowMs(),s.skippedWindows(),Math.min(realFrames,s.inputEndFrame()),Math.max(0,s.inputEndFrame()-realFrames)));
        boolean natural=s.inputEndFrame()<=realFrames;double due=s.inputEndFrame()*1000./44100,received=(s.receivedNanos()-origin)/1e6;
        csv.write((natural?String.format(Locale.ROOT,"%.6f",due):"")+String.format(Locale.ROOT,",%.6f,%.6f,",received,(dispatch-origin)/1e6)+(natural?String.format(Locale.ROOT,"%.6f",received-due):"")+String.format(Locale.ROOT,",%.6f%n",(dispatch-s.receivedNanos())/1e6));csv.flush();
    }
    private synchronized void closeResources(){
        java.util.List<String> failures=new ArrayList<>();TargetDataLine mic=capture;capture=null;
        if(mic!=null){try{mic.stop();}catch(RuntimeException failure){failures.add("microphone stop: "+failure);}try{mic.close();}catch(RuntimeException failure){failures.add("microphone close: "+failure);}}
        AudioInputStream in=stream;stream=null;if(in!=null)try{in.close();}catch(IOException|RuntimeException failure){failures.add("input close: "+failure);}
        WarningBackend b=backend;backend=null;if(b!=null)try{b.close();}catch(RuntimeException failure){failures.add("backend close: "+failure);}
        if(!failures.isEmpty())cleanupWarning=Ui.publicText("Resource cleanup warning: "+String.join("; ",failures));
    }
    String cleanupWarning(){return cleanupWarning;}
    @Override public void close(){running.set(false);closeResources();}
}
