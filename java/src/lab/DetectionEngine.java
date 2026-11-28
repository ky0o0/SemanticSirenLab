package lab;
import javax.sound.sampled.*;
import java.io.*;
import java.nio.file.*;
import java.time.*;
import java.util.*;
import java.util.concurrent.atomic.*;
/** Recorded-file or explicitly user-started microphone; YAMNet only, never extraction. */
final class DetectionEngine implements AutoCloseable {
    interface Listener{void score(WarningBackend.Score score,double inputSeconds);void status(String text);void finished(String text);}
    private final Path root;private final Listener listener;private final AtomicBoolean running=new AtomicBoolean();
    private volatile WarningBackend backend;private volatile AudioInputStream stream;private volatile TargetDataLine capture;private volatile long suppressedUntil;private volatile boolean cueActive;private Thread thread;private volatile boolean microphone;
    DetectionEngine(Path root,Listener listener){this.root=root;this.listener=listener;}
    void start(Path file,AudioEngine.Device mic,boolean explicitMicrophone){
        if(file==null&&(!explicitMicrophone||Boolean.getBoolean("lab.testMode")))throw new IllegalStateException("Microphone requires explicit user action outside test mode");
        if(!running.compareAndSet(false,true))throw new IllegalStateException("Detection already running");microphone=file==null;
        thread=new Thread(()->run(file,mic),"warning-input");thread.setDaemon(true);thread.start();
    }
    boolean running(){return running.get();}boolean microphone(){return microphone;}
    void cueStarted(){if(microphone){cueActive=true;WarningBackend b=backend;if(b!=null)b.enabled(false);}}
    void cueEnded(){if(microphone){suppressedUntil=System.nanoTime()+350_000_000L;cueActive=false;}}
    private void run(Path file,AudioEngine.Device mic){String finish="检测结束；恢复音乐音量";long lastFrame=-1;boolean blocked=false;
        try{
            listener.status("加载官方YAMNet（CPU；非提取模型）…");WarningBackend created=new WarningBackend(root,()->!running.get());backend=created;if(!running.get())return;
            int channels=2;
            if(file!=null){AudioInputStream raw=AudioSystem.getAudioInputStream(file.toFile());try{stream=AudioSystem.getAudioInputStream(AudioEngine.STEREO,raw);}catch(Exception e){raw.close();throw e;}}
            else{
                if(mic==null)throw new IOException("没有选择麦克风");TargetDataLine chosen=null;
                for(float rate:new float[]{44100,48000}){for(int ch:new int[]{1,2}){AudioFormat fmt=new AudioFormat(rate,16,ch,true,false);Mixer mixer=AudioSystem.getMixer(mic.info());DataLine.Info info=new DataLine.Info(TargetDataLine.class,fmt);if(!mixer.isLineSupported(info))continue;TargetDataLine candidate=(TargetDataLine)mixer.getLine(info);try{candidate.open(fmt,(int)(rate*.1)*ch*2);chosen=candidate;channels=ch;break;}catch(Exception e){candidate.close();}}if(chosen!=null)break;}
                if(chosen==null)throw new IOException("麦克风不支持44.1/48kHz PCM");capture=chosen;AudioInputStream nativeInput=new AudioInputStream(chosen);try{stream=AudioSystem.getAudioInputStream(new AudioFormat(44100,16,channels,true,false),nativeInput);}catch(Exception e){nativeInput.close();throw e;}chosen.start();
            }
            listener.status(microphone?"麦克风检测（不保存录音）；提示期间屏蔽并重新收集上下文":"文件按实时时钟输入；未自动播放文件");
            int frames=882;byte[] raw=new byte[frames*channels*2];float[] stereo=new float[frames*2];long total=0,padding=0,origin=System.nanoTime();
            Path directory=null;BufferedWriter csv=null;
            if(!microphone){directory=root.resolve("experiments/detection").resolve(Instant.now().toString().replace(':','-'));Files.createDirectories(directory);Files.writeString(directory.resolve("research-policy.json"),Json.stringify(Map.of("public_export_allowed",false,"reason","User file classification stays local by default")));csv=Files.newBufferedWriter(directory.resolve("scores.csv"));csv.write("input_end_frame,input_seconds,siren_score,horn_score,model_ms,resample_ms,resample_scale,cpu_one_core_pct,rss_bytes,software_window_ms,skipped_windows,real_input_end_frame,artificial_context_padding_frames\n");}
            try{
                while(running.get()){
                    int used=0;while(used<raw.length&&running.get()){int n=stream.read(raw,used,raw.length-used);if(n<0)break;if(n==0)throw new IOException("Audio source returned zero bytes");used+=n;}
                    if(used==0||!running.get())break;int valid=used/(channels*2);AudioEngine.decodeInto(raw,channels,valid,stereo,0);
                    boolean suppress=cueActive||System.nanoTime()<suppressedUntil;if(suppress!=blocked){created.enabled(!suppress);blocked=suppress;listener.status(suppress?"提示音回声屏蔽；此时存在检测盲区":"重新收集约975ms上下文");}
                    if(!suppress)created.offer(stereo,0,valid,total);total+=valid;
                    WarningBackend.Score score=created.latest();if(score!=null&&score.inputEndFrame()!=lastFrame){lastFrame=score.inputEndFrame();listener.score(score,total/44100.);if(csv!=null)write(csv,score,total);}
                    if(created.error()!=null)throw new IOException(created.error());
                    if(!microphone){long due=origin+(long)(total*1e9/44100);long wait=due-System.nanoTime();if(wait>0)Thread.sleep(wait/1_000_000,(int)(wait%1_000_000));}
                    else if(capture!=null&&capture.available()>capture.getBufferSize()*.85)throw new IOException("Microphone backlog; detection stopped safely");
                    if(used<raw.length)break;
                }
                if(!microphone&&running.get()&&total>0){
                    long finalEnd=total<=WarningBackend.WINDOW?WarningBackend.WINDOW:WarningBackend.WINDOW+((total-WarningBackend.WINDOW+WarningBackend.HOP-1)/WarningBackend.HOP)*WarningBackend.HOP;
                    padding=finalEnd-total;if(padding>0){listener.status("文件尾人工补零上下文："+padding+"帧；不是录音或声学延迟");created.offer(new float[(int)padding*2],0,(int)padding,total);finish="检测结束；恢复音乐（人工补零上下文"+padding+"帧）";}
                }
                long until=System.nanoTime()+3_000_000_000L;while(running.get()&&created.completed()+created.skipped()<created.offered()&&System.nanoTime()<until)Thread.sleep(10);
                if(running.get()&&created.error()!=null)throw new IOException(created.error());
                if(running.get()&&created.completed()+created.skipped()<created.offered())throw new IOException("文件尾窗口等待超时；结果不完整");
                WarningBackend.Score score=created.latest();if(score!=null&&score.inputEndFrame()!=lastFrame){listener.score(score,total/44100.);if(csv!=null)write(csv,score,total);}
                if(directory!=null){Map<String,Object> summary=new LinkedHashMap<>();summary.put("kind","actual YAMNet recorded-file detection");summary.put("input_frames",total);summary.put("artificial_tail_padding_frames",padding);summary.put("context_end_frames",total+padding);summary.put("padding_scope","Artificial file-only zero context; not recorded audio. CSV input_end_frame is context end; real_input_end_frame excludes padding.");summary.put("windows_offered",created.offered());summary.put("windows_completed",created.completed());summary.put("windows_skipped",created.skipped());summary.put("physical_microphone_opened",false);summary.put("input_audio_played",false);summary.put("has_extraction_output",false);Files.writeString(directory.resolve("summary.json"),Json.pretty(summary));}
            }finally{if(csv!=null)csv.close();}
        }catch(Exception e){if(running.get())finish="检测错误，恢复音乐："+Ui.publicText(e.toString());}
        finally{running.set(false);closeResources();listener.finished(finish);}
    }
    private static void write(BufferedWriter csv,WarningBackend.Score s,long realFrames)throws IOException{csv.write(String.format(Locale.ROOT,"%d,%.6f,%.9f,%.9f,%.6f,%.6f,%.8f,%.5f,%.0f,%.6f,%d,%d,%d%n",s.inputEndFrame(),s.inputEndFrame()/44100.,s.siren(),s.horn(),s.modelMs(),s.resampleMs(),s.resampleScale(),s.cpuPercent(),s.rssBytes(),s.softwareWindowMs(),s.skippedWindows(),Math.min(realFrames,s.inputEndFrame()),Math.max(0,s.inputEndFrame()-realFrames)));csv.flush();}
    private synchronized void closeResources(){TargetDataLine mic=capture;capture=null;if(mic!=null){mic.stop();mic.close();}AudioInputStream in=stream;stream=null;if(in!=null)try{in.close();}catch(IOException ignored){}WarningBackend b=backend;backend=null;if(b!=null)b.close();}
    @Override public void close(){running.set(false);closeResources();}
}
