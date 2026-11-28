package lab;
import javax.sound.sampled.*;
import java.io.*;
import java.nio.file.*;
import java.time.*;
import java.util.*;
import java.util.concurrent.atomic.*;
/** 真实音频管线；文件模式只替换输入源，不替换AI。默认关闭播放。 */
final class AudioEngine implements AutoCloseable {
    static final int RATE=44100,BLOCK=416;
    static final AudioFormat STEREO=new AudioFormat(RATE,16,2,true,false);
    record Device(Mixer.Info info){@Override public String toString(){return info.getName();}}
    record Metrics(long index,double modelMs,double ipcMs,double afterReadMs,double inputQueueMs,double outputQueueMs,double cpuBackend,double rssBackend,double inputRms,double outputRms,int deadlineMisses,int underruns,int limiterSamples,boolean ai){}
    interface Listener{
        void update(float[] raw,float[] extracted,Metrics metrics);
        void status(String message);void finished(String message);
        default boolean everyBlock(){return false;}
        default boolean wantsStems(){return false;}
        default void stems(float[] siren,float[] horn){}
        default void snapshot(float[] raw,float[] combined,float[] siren,float[] horn,Metrics metrics){update(raw,combined,metrics);stems(siren,horn);}
    }
    static java.util.List<Device> devices(boolean capture){
        java.util.List<Device> out=new ArrayList<>();
        for(Mixer.Info info:AudioSystem.getMixerInfo())try{
            Mixer mixer=AudioSystem.getMixer(info);Class<?> type=capture?TargetDataLine.class:SourceDataLine.class;
            if(Arrays.stream(capture?mixer.getTargetLineInfo():mixer.getSourceLineInfo()).anyMatch(line->type.isAssignableFrom(line.getLineClass())))out.add(new Device(info));
        }catch(IllegalArgumentException ignored){}
        return out;
    }
    private final Path root;private final Listener listener;
    private final AtomicBoolean running=new AtomicBoolean();private final Object resources=new Object();
    private volatile boolean ai=true,audible;private volatile double gain=.1;
    private volatile TargetDataLine capture;private volatile SourceDataLine playback;
    private volatile Backend backend;private volatile AudioInputStream fileStream;private Thread thread;
    private volatile String targets="siren",bellError;private volatile boolean bellSelected,independent;
    private volatile BellBackend bellBackend;private final AtomicBoolean bellStarting=new AtomicBoolean();
    private int block=832;private final AudioDsp dsp=new AudioDsp();
    AudioEngine(Path root,Listener listener){this.root=root;this.listener=listener;}
    void setAi(boolean value){ai=value;BellBackend bell=bellBackend;if(bell!=null)bell.enabled(value);if(!value)mute();}
    void setTargetSounds(String names,boolean bell,boolean separate){
        if(!names.isEmpty())Backend.mask(names);
        boolean changed=!targets.equals(names)||bellSelected!=bell||independent!=separate;targets=names;bellSelected=bell;independent=separate;
        if(changed)mute();
        if(!bell){BellBackend old=bellBackend;bellBackend=null;if(old!=null)old.close();bellError=null;}
        else if(running.get()&&bellBackend==null)requestBell();
    }
    BellBackend.Score bellScore(){BellBackend b=bellBackend;return b==null?null:b.latest();}
    String bellStatus(){BellBackend b=bellBackend;if(!bellSelected)return "OFF";if(bellError!=null)return bellError;if(bellStarting.get())return "loading";if(b==null)return "not loaded";if(b.error()!=null)return b.error();if(!ai)return "paused";return b.latest()==null?"collecting 975 ms context":"classification only";}
    private void loadBell(){
        synchronized(resources){if(bellBackend!=null||!running.get()||!bellSelected||!bellStarting.compareAndSet(false,true))return;}
        try{BellBackend created=new BellBackend(root,()->!running.get()||!bellSelected);synchronized(resources){if(!running.get()||!bellSelected){created.close();return;}created.enabled(ai);bellBackend=created;bellError=null;}}
        catch(Exception failure){if(running.get()&&bellSelected)bellError="Classifier unavailable: "+failure.getMessage();}
        finally{bellStarting.set(false);}
    }
    private void requestBell(){Thread loader=new Thread(this::loadBell,"optional-classifier-load");loader.setDaemon(true);loader.start();}
    void setGain(double value){if(!Double.isFinite(value))throw new IllegalArgumentException("Invalid gain");gain=Math.max(0,Math.min(.25,value));}
    synchronized void mute(){audible=false;SourceDataLine line=playback;playback=null;if(line!=null){line.stop();line.flush();line.close();}}
    void setAudible(boolean value){if(!value)mute();else if(running.get()&&ai&&!targets.isEmpty())audible=true;}
    void start(Device input,Device output,Path file,int threads){start(input,output,file,threads,832);}
    void start(Device input,Device output,Path file,int threads,int frames){
        if(frames!=416&&frames!=832&&frames!=1664)throw new IllegalArgumentException("Invalid block");
        if(!running.compareAndSet(false,true))throw new IllegalStateException("Already running");block=frames;ai=true;mute();
        thread=new Thread(()->run(input,output,file,threads),"audio-engine");thread.setDaemon(true);thread.start();
    }
    boolean isRunning(){return running.get();}
    boolean awaitStopped(long millis)throws InterruptedException{Thread t=thread;if(t!=null)t.join(millis);return t==null||!t.isAlive();}
    private void run(Device inputDevice,Device outputDevice,Path file,int threads){
        String finish="已停止；输出关闭";
        try{
            listener.status("加载官方39.pt（CPU）…");Backend created=new Backend(root,threads,block,()->!running.get(),targets.isEmpty()?"siren":targets,independent);
            synchronized(resources){if(!running.get()){created.close();return;}backend=created;}
            if(bellSelected){loadBell();if(targets.isEmpty()&&bellBackend==null)throw new IOException(bellStatus());}
            int channels;float nativeRate=RATE;InputStream source;
            if(file!=null){
                AudioInputStream original=AudioSystem.getAudioInputStream(file.toFile());channels=original.getFormat().getChannels();
                if(channels!=1&&channels!=2){original.close();throw new IOException("仅支持单/双声道；其他格式请在Test导入转换");}
                AudioInputStream converted;
                try{converted=AudioSystem.getAudioInputStream(new AudioFormat(RATE,16,channels,true,false),original);}catch(Exception e){original.close();throw e;}
                synchronized(resources){if(!running.get()){converted.close();return;}fileStream=converted;}source=converted;
            }else{
                if(inputDevice==null)throw new IOException("没有可用麦克风；请用Test文件实验");
                TargetDataLine chosen=null;channels=2;
                for(float rate:new float[]{44100,48000}){
                    for(int ch:new int[]{2,1}){
                        Mixer mixer=AudioSystem.getMixer(inputDevice.info());AudioFormat fmt=new AudioFormat(rate,16,ch,true,false);DataLine.Info info=new DataLine.Info(TargetDataLine.class,fmt);
                        if(!mixer.isLineSupported(info))continue;TargetDataLine candidate=(TargetDataLine)mixer.getLine(info);
                        try{candidate.open(fmt,(int)(rate*.06)*ch*2);chosen=candidate;channels=ch;nativeRate=rate;break;}catch(LineUnavailableException|IllegalArgumentException e){candidate.close();}
                    }if(chosen!=null)break;
                }
                if(chosen==null)throw new IOException("麦克风不支持44.1/48kHz PCM");
                synchronized(resources){if(!running.get()){chosen.close();return;}capture=chosen;}
                AudioInputStream nativeStream=new AudioInputStream(chosen);AudioInputStream converted;
                try{converted=AudioSystem.getAudioInputStream(new AudioFormat(RATE,16,channels,true,false),nativeStream);}catch(Exception e){nativeStream.close();throw e;}
                synchronized(resources){if(!running.get()){converted.close();return;}fileStream=converted;}source=converted;chosen.start();
            }
            listener.status((file==null?"麦克风":"文件")+"："+channels+"声道，"+nativeRate+"Hz；"+(channels==1?"单声道复制，非真实双耳":"普通立体声，非已证实双耳")+"；输出关闭");
            float[] window=new float[(block+64)*2],silence=new float[block*2],played=new float[block*2];byte[] raw=new byte[(block+32)*channels*2],pcm=new byte[block*4];
            Path logs=root.resolve("experiments/sessions");Files.createDirectories(logs);String id=LocalDateTime.now().toString().replace(':','-');
            Properties meta=new Properties();meta.setProperty("source",file==null?"microphone: not recorded":file.toAbsolutePath().toString());meta.setProperty("input_channels",Integer.toString(channels));meta.setProperty("capture_rate",Float.toString(nativeRate));meta.setProperty("model_rate","44100");meta.setProperty("block_frames",Integer.toString(block));meta.setProperty("threads",Integer.toString(threads));meta.setProperty("input_device",inputDevice==null?"none":inputDevice.toString());meta.setProperty("output_device",outputDevice==null?"none":outputDevice.toString());meta.setProperty("acoustic_e2e_verified","false");
            meta.setProperty("initial_targets",targets);meta.setProperty("independent_strategy",Boolean.toString(independent));meta.setProperty("bell_classification_selected",Boolean.toString(bellSelected));meta.setProperty("core_preloaded_for_target_switching","true");
            try(OutputStream out=Files.newOutputStream(logs.resolve(id+".properties"))){meta.store(out,"Local performance metadata; no microphone audio");}
            var os=java.lang.management.ManagementFactory.getPlatformMXBean(com.sun.management.OperatingSystemMXBean.class);
            try(SessionLog csv=new SessionLog(logs.resolve(id+".csv"),"block,ai,model_ms,ipc_roundtrip_ms,after_read_to_enqueue_ms,input_queue_ms,output_queue_ms,backend_cpu_one_core_pct,backend_rss_bytes,input_rms,played_rms,deadline_misses,output_empty_events,limiter_samples,acoustic_e2e_ms,output_enabled,gain,java_cpu_time_ns,java_heap_used_bytes,elapsed_ms,input_start_frame,valid_output_frames,target_mask,independent_strategy,bell_selected,classifier_model_ms,classifier_input_end_frame,classifier_skipped_windows,classifier_resample_common_scale")){
                long index=0,loaded=0,origin=System.nanoTime(),lastUi=0;int misses=0,underruns=0;boolean first=true,previousAi=ai,previousStrategy=independent;String previousTargets=targets;
                while(running.get()){
                    int frames=first?block+32:block,length=frames*channels*2,used=0;Arrays.fill(raw,(byte)0);
                    while(used<length&&running.get()){
                        int n=source.read(raw,used,length-used);if(n<0)break;if(n==0)throw new IOException("音频设备返回0字节，已停止");used+=n;
                    }
                    loaded+=used/(channels*2);if(!running.get()||loaded<=index*block)break;long readDone=System.nanoTime();
                    if(!first)System.arraycopy(window,block*2,window,0,128);
                    decodeInto(raw,channels,frames,window,first?64:128);first=false;
                    TargetDataLine in=capture;double inQueue=in==null?0:in.available()/(channels*2.0*nativeRate)*1000;
                    if(inQueue>50)throw new IOException("采集队列超过50ms，已停止以免积压");
                    boolean currentAi=ai;String currentTargets=targets;boolean separate=independent;
                    if(currentAi!=previousAi){created.reset();dsp.reset();previousAi=currentAi;}
                    int valid=(int)Math.min(block,loaded-index*block);BellBackend classifier=bellBackend;
                    if(classifier!=null){classifier.enabled(currentAi&&bellSelected);if(currentAi&&bellSelected)classifier.offer(window,64,valid,index*block);}
                    created.setIndependent(separate);if(!currentTargets.isEmpty())created.setTargets(currentTargets);
                    if(!currentTargets.equals(previousTargets)||separate!=previousStrategy){created.reset();dsp.reset();previousTargets=currentTargets;previousStrategy=separate;}
                    long before=System.nanoTime();Backend.Result result=currentAi&&!currentTargets.isEmpty()?created.process(window):new Backend.Result(silence,0,Double.NaN,Double.NaN);
                    double ipc=(System.nanoTime()-before)/1e6;if(ipc>block*1000.0/RATE)misses++;
                    int clipped=dsp.render(result.audio(),played,gain,audible&&currentAi&&ai&&!currentTargets.isEmpty());
                    if(audible&&currentAi&&running.get()&&!currentTargets.isEmpty()){
                        if(outputDevice==null)throw new IOException("未选择输出设备");
                        if(playback==null){
                            SourceDataLine line=(SourceDataLine)AudioSystem.getMixer(outputDevice.info()).getLine(new DataLine.Info(SourceDataLine.class,STEREO));
                            try{line.open(STEREO,block*4*3);}catch(Exception e){line.close();throw e;}
                            synchronized(this){if(!audible||!running.get()){line.close();}else{playback=line;dsp.reset();}}
                        }
                        SourceDataLine line=playback;
                        if(line!=null&&audible){
                            if(line.isRunning()&&line.available()==line.getBufferSize()&&index>0)underruns++;
                            encodeInto(played,pcm);int bytes=(file==null?block:valid)*4;boolean starting=!line.isRunning();
                            if(line.write(pcm,0,bytes)!=bytes&&audible&&running.get())throw new IOException("输出设备写入中断");
                            if(starting&&line.isOpen()&&audible)line.start();
                        }
                    }
                    SourceDataLine line=playback;double outQueue=line==null?0:(line.getBufferSize()-line.available())/(4.0*RATE)*1000;
                    double after=(System.nanoTime()-readDone)/1e6,inputRms=rms(window,64,block*2),outputRms=audible?rms(played):0;
                    Metrics m=new Metrics(index,result.modelMs(),ipc,after,inQueue,outQueue,result.cpuPercent(),result.rssBytes(),inputRms,outputRms,misses,underruns,clipped,currentAi);
                    long now=System.nanoTime();BellBackend.Score score=bellScore();csv.append(index,currentAi,result.modelMs(),ipc,after,inQueue,outQueue,result.cpuPercent(),result.rssBytes(),inputRms,outputRms,misses,underruns,clipped,null,audible,gain,os.getProcessCpuTime(),Runtime.getRuntime().totalMemory()-Runtime.getRuntime().freeMemory(),(now-origin)/1e6,index*block,valid,currentTargets.isEmpty()?0:Backend.mask(currentTargets),separate,bellSelected,score==null?null:score.modelMs(),score==null?null:score.inputEndFrame(),score==null?null:score.skippedWindows(),score==null?null:score.resampleScale());
                    if(listener.everyBlock()||now-lastUi>=100_000_000L){listener.snapshot(Arrays.copyOfRange(window,64,64+block*2),result.audio().clone(),!listener.wantsStems()||result.siren()==null?null:result.siren().clone(),!listener.wantsStems()||result.horn()==null?null:result.horn().clone(),m);lastUi=now;}
                    index++;
                    if(file!=null){long due=origin+(long)(index*block*1e9/RATE);long wait=due-System.nanoTime();if(wait>0)Thread.sleep(wait/1_000_000,(int)(wait%1_000_000));}
                    if(used<length&&loaded<=index*block)break;
                }
            }
            if(file!=null&&audible&&running.get()){
                long until=System.nanoTime()+200_000_000L;SourceDataLine line=playback;
                while(line!=null&&line.isOpen()&&audible&&running.get()&&line.available()<line.getBufferSize()&&System.nanoTime()<until)Thread.sleep(2);
            }
        }catch(Exception e){if(running.get()){
            finish="错误，输出已关闭："+e.getMessage();try{Files.createDirectories(root.resolve("experiments/logs"));Files.writeString(root.resolve("experiments/logs/audio-errors.log"),Instant.now()+" "+e+System.lineSeparator(),StandardOpenOption.CREATE,StandardOpenOption.APPEND);}catch(IOException ignored){}
        }}finally{running.set(false);closeResources();listener.finished(finish);}
    }
    static void decodeInto(byte[] bytes,int channels,int frames,float[] out,int offset){
        for(int frame=0;frame<frames;frame++)for(int ch=0;ch<2;ch++){int at=(frame*channels+Math.min(ch,channels-1))*2;out[offset+frame*2+ch]=(short)((bytes[at]&255)|(bytes[at+1]<<8))/32768f;}
    }
    static float[] decode(byte[] bytes,int channels){float[] out=new float[bytes.length/channels];decodeInto(bytes,channels,bytes.length/(channels*2),out,0);return out;}
    static void encodeInto(float[] values,byte[] result){for(int i=0;i<values.length;i++){if(!Float.isFinite(values[i]))throw new IllegalArgumentException("Invalid PCM");int v=Math.round(Math.max(-1,Math.min(1,values[i]))*32767);result[2*i]=(byte)v;result[2*i+1]=(byte)(v>>8);}}
    static byte[] encode(float[] values){byte[] bytes=new byte[values.length*2];encodeInto(values,bytes);return bytes;}
    static double rms(float[] values){return rms(values,0,values.length);}
    static double rms(float[] values,int start,int count){double sum=0;for(int i=start;i<start+count;i++)sum+=values[i]*values[i];return Math.sqrt(sum/count);}
    private void closeResources(){
        mute();synchronized(resources){BellBackend classifier=bellBackend;bellBackend=null;if(classifier!=null)classifier.close();TargetDataLine in=capture;capture=null;if(in!=null){in.stop();in.flush();in.close();}AudioInputStream stream=fileStream;fileStream=null;if(stream!=null)try{stream.close();}catch(IOException ignored){}Backend b=backend;backend=null;if(b!=null)b.close();}
    }
    @Override public void close(){running.set(false);closeResources();}
}
