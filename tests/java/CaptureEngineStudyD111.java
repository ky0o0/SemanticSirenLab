package lab;

import javax.sound.sampled.*;
import java.io.*;
import java.lang.reflect.*;
import java.nio.file.*;
import java.security.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import java.util.concurrent.locks.LockSupport;
import java.util.function.*;

/** Actual unchanged DetectionEngine via virtual Java Sound SPI and YD01 child.
 * No real microphone, output, AI, GUI, external music, or system sound settings.
 */
public final class CaptureEngineStudyD111 {
    static void check(boolean value,String why){if(!value)throw new AssertionError(why);}
    static void waitFor(BooleanSupplier done,long milliseconds)throws Exception{long end=System.nanoTime()+milliseconds*1_000_000L;while(!done.getAsBoolean()&&System.nanoTime()<end)Thread.sleep(2);check(done.getAsBoolean(),"Bounded wait expired");}
    static long tail(DetectionEngine engine)throws Exception{Field field=DetectionEngine.class.getDeclaredField("suppressedUntil");field.setAccessible(true);return field.getLong(engine);}
    static String sha(Class<?> cls)throws Exception{try(InputStream input=cls.getResourceAsStream(cls.getSimpleName()+".class")){return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(input.readAllBytes()));}}
    static List<String> command(Path trace,int predictionMs){String cp=Arrays.stream(System.getProperty("java.class.path").split(File.pathSeparator)).map(p->Path.of(p).toAbsolutePath().toString()).collect(java.util.stream.Collectors.joining(File.pathSeparator));return List.of(Path.of(System.getProperty("java.home"),"bin/java.exe").toString(),"-cp",cp,"lab.CaptureMarkerWorkerD111",trace.toString(),""+predictionMs);}

    static final class Scenario {
        final String name;final AudioFormat format;final int lagMs,packetMs,zeroAt;final long cueAtMs;final TargetDataLine line;
        final List<Map<String,Object>> nativeReads=new CopyOnWriteArrayList<>(),levels=new CopyOnWriteArrayList<>(),scores=new CopyOnWriteArrayList<>();
        final List<String> statuses=new CopyOnWriteArrayList<>();
        volatile boolean open,started,armed;volatile long origin,gateStart,gateEndCall,gateUntil,position,reads;volatile int bufferSize,opens,closes,stops,flushes;
        volatile String finished="";volatile DetectionEngine engine;Thread controller;volatile Map<String,Object> backendBeforeStop=Map.of();
        Scenario(String name,int rate,int channels,int lagMs,int packetMs,int zeroAt,long cueAtMs){
            this.name=name;format=new AudioFormat(rate,16,channels,true,false);this.lagMs=lagMs;this.packetMs=packetMs;this.zeroAt=zeroAt;this.cueAtMs=cueAtMs;
            line=(TargetDataLine)Proxy.newProxyInstance(getClass().getClassLoader(),new Class<?>[]{TargetDataLine.class},(proxy,method,args)->{
                return switch(method.getName()){
                    case "open" -> {check(!open,"Repeated virtual open");check(args!=null&&args.length>=1&&((AudioFormat)args[0]).matches(format),"Unexpected capture format");bufferSize=args.length==2?(int)args[1]:(int)format.getSampleRate()/10*format.getFrameSize();open=true;opens++;yield null;}
                    case "start" -> {started=true;yield null;}
                    case "stop" -> {started=false;stops++;yield null;}
                    case "close" -> {if(open){open=false;started=false;closes++;}yield null;}
                    case "read" -> read((byte[])args[0],(int)args[1],(int)args[2]);
                    case "available" -> (int)(format.getSampleRate()*lagMs/1000)*format.getFrameSize();
                    case "getBufferSize" -> bufferSize;
                    case "getFormat" -> format;
                    case "isOpen" -> open;
                    case "isRunning","isActive" -> started;
                    case "getFramePosition" -> (int)position;
                    case "getLongFramePosition" -> position;
                    case "getMicrosecondPosition" -> position*1_000_000L/(long)format.getSampleRate();
                    case "getLevel" -> 0f;
                    case "getLineInfo" -> new DataLine.Info(TargetDataLine.class,format);
                    case "getControls" -> new Control[0];
                    case "isControlSupported" -> false;
                    case "getControl" -> throw new IllegalArgumentException("Virtual capture has no controls");
                    case "flush" -> {flushes++;yield null;}
                    case "drain","addLineListener","removeLineListener" -> null;
                    case "toString" -> "Generated D111 input only";
                    case "hashCode" -> System.identityHashCode(proxy);
                    case "equals" -> proxy==args[0];
                    default -> throw new AssertionError("Unexpected virtual input method: "+method);
                };
            });
        }
        int read(byte[] bytes,int offset,int length)throws Exception{
            check(armed&&open&&started,"Read before prepared barrier or after close");reads++;
            if(reads==zeroAt)return 0;
            if(reads==1&&name.contains("stall-complete-gate")){
                long bounded=origin+2_000_000_000L;
                while(open&&(tail(engine)==0||System.nanoTime()<tail(engine)+50_000_000L)&&System.nanoTime()<bounded)LockSupport.parkNanos(2_000_000L);
            }
            int frames=length/format.getFrameSize();if(packetMs>0)frames=Math.min(frames,(int)(format.getSampleRate()*packetMs/1000));
            if(frames==0)return 0;long end=position+frames;long deadline=origin+lagMs*1_000_000L+end*1_000_000_000L/(long)format.getSampleRate();
            while(open&&started&&System.nanoTime()<deadline){LockSupport.parkNanos(Math.min(2_000_000L,deadline-System.nanoTime()));if(Thread.interrupted())throw new InterruptedException("Virtual read cancelled");}
            if(!open||!started)return 0;
            long until=tail(engine);int markers=0;
            for(int i=0;i<frames;i++){
                long captured=origin+(position+i)*1_000_000_000L/(long)format.getSampleRate();boolean mark=until==0||captured<until;
                int sample=mark?16384:0;if(mark)markers++;
                for(int c=0;c<format.getChannels();c++){int at=offset+(i*format.getChannels()+c)*2;bytes[at]=(byte)sample;bytes[at+1]=(byte)(sample>>>8);}
            }
            nativeReads.add(Map.of("start_native_frame",position,"end_native_frame",end,"marker_frames",markers,
                "read_complete_elapsed_ms",(System.nanoTime()-origin)/1e6,"gate_until_elapsed_ms",until==0?-1:(until-origin)/1e6));position=end;return frames*format.getFrameSize();
        }
        void arm(DetectionEngine engine,long stopAtMs){
            this.engine=engine;origin=System.nanoTime();armed=true;
            controller=new Thread(()->{try{
                if(cueAtMs>=0){await(origin+cueAtMs*1_000_000L);if(!open)return;gateStart=System.nanoTime();engine.cueStarted();
                    if(stopAtMs>=0&&stopAtMs<cueAtMs+240){await(origin+stopAtMs*1_000_000L);snapshot();engine.close();return;}
                    await(gateStart+240_000_000L);if(!open)return;engine.cueEnded();gateEndCall=System.nanoTime();gateUntil=tail(engine);}
                if(stopAtMs>=0){await(origin+stopAtMs*1_000_000L);snapshot();engine.close();}
            }catch(Exception e){statuses.add("controller failure: "+e);engine.close();}},"d111-virtual-cue");controller.setDaemon(true);controller.start();
        }
        void await(long deadline)throws InterruptedException{while(open&&System.nanoTime()<deadline){LockSupport.parkNanos(Math.min(2_000_000L,deadline-System.nanoTime()));if(Thread.interrupted())throw new InterruptedException();}}
        void snapshot()throws Exception{Field f=DetectionEngine.class.getDeclaredField("backend");f.setAccessible(true);WarningBackend b=(WarningBackend)f.get(engine);if(b!=null)synchronized(b){Field e=WarningBackend.class.getDeclaredField("enabled");e.setAccessible(true);backendBeforeStop=Map.of("enabled",e.getBoolean(b),"offered",b.offered(),"completed",b.completed());}}
        Map<String,Object> result(){Map<String,Object> value=new LinkedHashMap<>();value.put("scenario",name);value.put("native_rate",format.getSampleRate());value.put("channels",format.getChannels());value.put("fixed_capture_lag_ms",lagMs);value.put("packet_ms",packetMs);value.put("zero_at_read",zeroAt);value.put("virtual_open_calls",opens);value.put("virtual_close_calls",closes);value.put("virtual_stop_calls",stops);value.put("flush_calls",flushes);value.put("gate_start_elapsed_ms",gateStart==0?-1:(gateStart-origin)/1e6);value.put("gate_until_elapsed_ms",gateUntil==0?-1:(gateUntil-origin)/1e6);value.put("finished",finished);value.put("statuses",statuses);value.put("native_reads",nativeReads);value.put("input_levels",levels);value.put("published_marker_measurements",scores);value.put("backend_before_stop",backendBeforeStop);value.put("AI_model_loaded",false);value.put("physical_microphone_opened",false);value.put("physical_output_opened",false);return value;}
    }

    static Scenario run(Path root,DetectorService models,Scenario source,long stopAtMs,boolean firstScore)throws Exception{
        VirtualCaptureProviderD111.selected=source;AtomicReference<DetectionEngine> ref=new AtomicReference<>();
        DetectionEngine engine=new DetectionEngine(root,new DetectionEngine.Listener(){
            public void status(String text){source.statuses.add(text);}
            public void prepared(){source.arm(ref.get(),stopAtMs);}
            public void inputLevel(InputLevel.Sample sample){Map<String,Object> row=new LinkedHashMap<>();row.put("start_frame",sample.startFrame());row.put("end_frame",sample.endFrame());row.put("suppressed",sample.echoSuppressed());row.put("wall_elapsed_ms",(System.nanoTime()-source.origin)/1e6);row.put("peak_dbfs",Double.isFinite(sample.peakDbfs())?sample.peakDbfs():null);source.levels.add(row);}
            public void score(WarningBackend.Score score,double seconds){Map<String,Object> row=new LinkedHashMap<>();row.put("input_end_frame",score.inputEndFrame());row.put("marker_fraction_NOT_AI_score",score.siren());row.put("marker_samples",Math.round(score.siren()*42998));row.put("received_elapsed_ms",(score.receivedNanos()-source.origin)/1e6);row.put("dispatch_elapsed_ms",(System.nanoTime()-source.origin)/1e6);source.scores.add(row);if(firstScore)ref.get().close();}
            public void finished(String text){source.finished=text;}
        },models);ref.set(engine);
        try{engine.start(null,new AudioEngine.Device(VirtualCaptureProviderD111.INFO),true);waitFor(()->!source.finished.isEmpty(),6500);}
        finally{engine.close();if(source.controller!=null){source.controller.interrupt();source.controller.join(300);}Files.writeString(root.resolve("scenario-"+source.name+"-attempt.json"),Json.pretty(source.result()));}
        check(source.opens==1&&source.closes==1,"Virtual line cleanup failed");check(!engine.running(),"Engine remained running");
        return source;
    }

    public static void main(String[] args)throws Exception{
        System.setProperty("lab.testMode","true");Path root=Path.of(args[0]).toAbsolutePath(),out=Path.of(args[1]).toAbsolutePath();Files.createDirectories(out);long wholeDeadline=System.nanoTime()+90_000_000_000L;
        List<Map<String,Object>> results=new ArrayList<>();List<String> checks=new ArrayList<>();
        // Each basic case has its own retained fixture service. No actual classifier.
        Object[][] cases={
            {"mono44100-phase30",44100,1,0,0,0,30L},{"stereo44100-phase35",44100,2,0,0,0,35L},
            {"mono44100-partial7ms",44100,1,0,7,0,30L},{"mono44100-queued80ms",44100,1,80,0,0,30L},
            {"mono48000-converter",48000,1,0,0,0,30L},{"mono48000-queued80ms",48000,1,80,0,0,30L},
            {"mono44100-backlog95ms",44100,1,95,0,0,30L},{"mono44100-zero-read",44100,1,0,0,3,30L}};
        for(Object[] c:cases){check(System.nanoTime()<wholeDeadline,"Study time budget reached");String name=(String)c[0];Path trace=out.resolve(name+"-worker.csv");
            try(DetectorService models=new DetectorService(cancel->new WarningRuntime(root,cancel,command(trace,0)))){
                models.preload();waitFor(models::ready,3000);Scenario s=run(root,models,new Scenario(name,(int)c[1],(int)c[2],(int)c[3],(int)c[4],(int)c[5],(long)c[6]),-1,true);
                if(name.contains("backlog"))check(s.finished.contains("backlog"),"Backlog did not stop safely");
                else if(name.contains("zero-read"))check(s.finished.contains("zero bytes"),"Zero read not surfaced");
                else{check(!s.scores.isEmpty(),"No restored context");check(!s.finished.contains("错误"),"Unexpected virtual capture failure: "+s.finished);check(s.gateUntil>0,"Cue tail not measured");
                    Map<String,Object> first=s.scores.get(0);long end=((Number)first.get("input_end_frame")).longValue(),count=((Number)first.get("marker_samples")).longValue();
                    if((int)c[1]==44100){long cutoff=((s.gateUntil-s.origin)*44100L+999_999_999L)/1_000_000_000L;long predicted=Math.max(0,Math.min(end,cutoff)-(end-42998));check(count==predicted,"Actual engine window differs from independent source-clock marker equation");first.put("independent_predicted_marker_samples",predicted);}
                }
                results.add(s.result());Files.writeString(out.resolve(name+".json"),Json.pretty(s.result()));checks.add(name);
            }
        }
        for(boolean inflight:new boolean[]{false,true}){
            String group=inflight?"stop-inflight-restart":"stop-during-cue-restart";Path trace=out.resolve(group+"-worker.csv");
            try(DetectorService models=new DetectorService(cancel->new WarningRuntime(root,cancel,command(trace,inflight?200:0)))){
                models.preload();waitFor(models::ready,3000);long pid=models.pid();
                Scenario first=run(root,models,new Scenario(group+"-first",44100,1,0,0,0,inflight?1005:30),inflight?1030:100,false);
                check(first.scores.isEmpty(),"Stopped/old generation delivered a measurement");
                Scenario second=run(root,models,new Scenario(group+"-second",44100,1,0,0,0,30),-1,true);
                check(models.pid()==pid,"Stop/restart replaced retained protocol worker");check(second.scores.size()==1,"Restart had stale/duplicate result");
                check(((Number)second.scores.get(0).get("input_end_frame")).longValue()<100000,"Restart did not reset input timeline");
                results.add(first.result());results.add(second.result());Files.writeString(out.resolve(group+".json"),Json.pretty(Map.of("same_worker_pid",true,"first",first.result(),"second",second.result())));checks.add(group);
            }
        }
        Map<String,Object> loaded=new LinkedHashMap<>();for(Class<?> cls:List.of(DetectionEngine.class,WarningWindowBuffer.class,WarningBackend.class,WarningRuntime.class,DetectorService.class))loaded.put(cls.getName(),sha(cls));
        Files.writeString(out.resolve("summary.json"),Json.pretty(Map.of("passed",true,"checks",checks,"scenario_runs",results.size(),"java_runtime",System.getProperty("java.runtime.version"),"loaded_class_sha256",loaded,"AI_model_loaded",false,"physical_microphone_opened",false,"physical_output_opened",false,"scope","Actual production DetectionEngine/JavaSound conversion with generated PCM and marker-count YD01 fixture. No physical echo or semantic metrics.")));
        System.out.println("PASS "+checks.size()+" actual-engine virtual-capture groups; no AI or physical devices");
    }
}
