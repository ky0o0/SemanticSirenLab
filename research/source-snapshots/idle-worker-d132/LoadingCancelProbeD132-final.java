package lab;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
/** Diagnose the existing loading-cancellation boundary without extending limits. */
public final class LoadingCancelProbeD132 {
 public static void main(String[] args)throws Exception{
  Path root=Path.of(args[0]),out=Path.of(args[1]);if(Files.exists(out))throw new IllegalArgumentException("Preserve diagnostic");
  AtomicInteger trueCancel=new AtomicInteger();DetectorService service=new DetectorService(stop->new WarningRuntime(root,()->{boolean v=stop.getAsBoolean();if(v)trueCancel.incrementAndGet();return v;},DetectorServiceTest.command(800,1,false)));
  ExecutorService executor=Executors.newSingleThreadExecutor();List<Map<String,Object>> trace=new ArrayList<>();long start=System.nanoTime();
  try{
   service.preload();AtomicBoolean cancel=new AtomicBoolean();Future<?> request=executor.submit(()->{try{service.acquire(cancel::get);throw new AssertionError("Cancelled request acquired");}catch(InterruptedException expected){}catch(Exception failure){throw new RuntimeException(failure);}});
   Thread.sleep(60);cancel.set(true);request.get(2,TimeUnit.SECONDS);
   long until=System.nanoTime()+6_000_000_000L;
   do{trace.add(Map.of("elapsed_ms",(System.nanoTime()-start)/1e6,"state",service.state(),"ready",service.ready(),"failure",service.failure(),"worker_observed_true_cancellation",trueCancel.get()));if(service.ready()||service.state().equals("failed"))break;Thread.sleep(100);}while(System.nanoTime()<until);
   Files.createDirectories(out.getParent());Files.writeString(out,Json.pretty(Map.of("ready",service.ready(),"trace",trace,"java_runtime",System.getProperty("java.runtime.version"),"new_AI_calls",0,"physical_audio_opened",false)));
   System.out.println("Loading-cancel diagnostic: ready="+service.ready()+",state="+service.state()+",failure="+service.failure());
  }finally{service.close();executor.shutdownNow();}
 }
}
