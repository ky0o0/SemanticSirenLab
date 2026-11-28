package lab;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
/** Actual factory/handshake/silence and child-tree cleanup, including startup cancellation. */
public final class DetectorLifecycleTest {
    public static void main(String[] args)throws Exception{
        System.setProperty("lab.testMode","true");Path root=Path.of(args[0]),out=Path.of(args[1]);if(Files.exists(out))throw new IllegalArgumentException("Preserve prior lifecycle measurements");
        List<Map<String,Object>> cases=new ArrayList<>();
        for(String mode:args.length>2?List.of(args[2]):List.of("tensorflow","litert-float")){
            System.setProperty("lab.detectorBackend",mode);
            for(int repeat=0;repeat<3;repeat++){
                long start=System.nanoTime();WarningBackend b=new WarningBackend(root,()->false);double ready=(System.nanoTime()-start)/1e6;var handles=children();
                try{
                    b.offer(new float[WarningBackend.WINDOW*2],0,WarningBackend.WINDOW);long until=System.nanoTime()+5_000_000_000L;
                    while(b.latest()==null&&b.error()==null&&System.nanoTime()<until)Thread.sleep(5);
                    var score=b.latest();if(score==null||b.error()!=null||b.completed()!=1||b.skipped()!=0)throw new AssertionError("Actual silence protocol response failed");
                    cases.add(new LinkedHashMap<>(Map.of("backend",mode,"repeat",repeat+1,"constructor_ready_ms",ready,"actual_model_ms",score.modelMs(),"backend_reported_rss_bytes",score.rssBytes(),"owned_child_processes_observed",handles.size(),"physical_audio_opened",false)));
                }finally{b.close();}
                awaitReleased(handles);awaitClientThreads();
            }
            AtomicBoolean cancelled=new AtomicBoolean();ExecutorService init=Executors.newSingleThreadExecutor();Future<?> task=init.submit(()->{try(WarningBackend unexpected=new WarningBackend(root,cancelled::get)){throw new AssertionError("Cancelled constructor completed unexpectedly");}catch(Exception expected){if(!cancelled.get())throw new RuntimeException(expected);}});
            try{Thread.sleep(80);var handles=children();long start=System.nanoTime();cancelled.set(true);task.get(6,TimeUnit.SECONDS);awaitReleased(handles);awaitClientThreads();cases.add(new LinkedHashMap<>(Map.of("backend",mode,"startup_cancel_passed",true,"startup_cancel_and_release_ms",(System.nanoTime()-start)/1e6,"owned_children_observed_before_cancel",handles.size())));}finally{init.shutdownNow();}
        }
        Map<String,Object> report=new LinkedHashMap<>();report.put("passed",true);report.put("java_runtime",System.getProperty("java.runtime.version"));report.put("scope","Actual Java factory, 3 fresh Python processes per selected runtime, digital silence, startup cancellation and all observed descendants/client threads released; not cold boot or real negative-recording accuracy");report.put("thread_environment","Worker defaults; no global environment changed, filesystem cache not cleared");report.put("cases",cases);report.put("active_float_model",Json.parse(Files.readString(root.resolve(".runtime/models/yamnet-h5-float.json"))));report.put("physical_microphone_opened",false);report.put("physical_output_opened",false);Files.createDirectories(out.getParent());Files.writeString(out,Json.pretty(report));System.out.println(Json.pretty(report));
    }
    static List<ProcessHandle> children(){return ProcessHandle.current().descendants().toList();}
    static void awaitReleased(List<ProcessHandle> handles)throws Exception{long until=System.nanoTime()+3_000_000_000L;while(handles.stream().anyMatch(ProcessHandle::isAlive)&&System.nanoTime()<until)Thread.sleep(10);if(handles.stream().anyMatch(ProcessHandle::isAlive)||ProcessHandle.current().descendants().anyMatch(ProcessHandle::isAlive))throw new AssertionError("Owned Python child survived close/cancel");}
    static void awaitClientThreads()throws Exception{long until=System.nanoTime()+3_000_000_000L;while(hasClientThreads()&&System.nanoTime()<until)Thread.sleep(10);if(hasClientThreads())throw new AssertionError("Warning client/watchdog thread survived close");}
    static boolean hasClientThreads(){return Thread.getAllStackTraces().keySet().stream().anyMatch(t->t.isAlive()&&(t.getName().equals("warning-classifier-client")||t.getName().equals("warning-watchdog")));}
}
