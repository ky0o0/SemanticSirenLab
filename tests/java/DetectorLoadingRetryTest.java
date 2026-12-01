package lab;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import java.util.function.*;
/** Explicit retry between failed future publication and acquire's cleanup. */
public final class DetectorLoadingRetryTest {
 static void waitFor(BooleanSupplier b,long ms)throws Exception{long end=System.nanoTime()+ms*1_000_000L;while(!b.getAsBoolean()&&System.nanoTime()<end)Thread.sleep(5);if(!b.getAsBoolean())throw new AssertionError("Bounded loading retry condition timed out");}
 public static void main(String[] args)throws Exception{
  Path root=Path.of(args[0]),out=Path.of(args[1]);boolean requireFixed=Boolean.parseBoolean(args[2]);if(Files.exists(out))throw new IllegalArgumentException("Preserve failed loading-retry observation");
  AtomicInteger builds=new AtomicInteger();List<Process> owned=new java.util.concurrent.CopyOnWriteArrayList<>();
  DetectorService service=new DetectorService(stop->{WarningRuntime r=new WarningRuntime(root,stop,DetectorServiceTest.command(1,1,builds.incrementAndGet()==1));var f=WarningRuntime.class.getDeclaredField("process");f.setAccessible(true);owned.add((Process)f.get(r));return r;});
  ExecutorService executor=Executors.newSingleThreadExecutor();CountDownLatch ownerPaused=new CountDownLatch(1),resumeOwner=new CountDownLatch(1);boolean passed=false;String originalFailure="";
  try{
   Future<String> request=executor.submit(()->{try{service.acquire(()->{ownerPaused.countDown();try{if(!resumeOwner.await(5,TimeUnit.SECONDS))throw new AssertionError("Fixture owner pause limit");}catch(InterruptedException interrupted){Thread.currentThread().interrupt();return true;}return false;});throw new AssertionError("Bad initial warmup unexpectedly acquired");}catch(Exception expected){return expected.getClass().getSimpleName();}});
   if(!ownerPaused.await(2,TimeUnit.SECONDS))throw new AssertionError("Acquire did not reserve before fixture pause");
   waitFor(()->service.state().equals("failed"),5000);originalFailure=service.failure();service.retry();service.retry();
   if(builds.get()!=1)throw new AssertionError("Retry stole reserved startup request");resumeOwner.countDown();String acquireFailure=request.get(3,TimeUnit.SECONDS);
   long until=System.nanoTime()+1_200_000_000L;while(!service.ready()&&System.nanoTime()<until)Thread.sleep(5);
   passed=service.ready()&&builds.get()==2;
   Files.createDirectories(out.getParent());Files.writeString(out,Json.pretty(Map.of("passed",passed,"factory_builds",builds.get(),"failed_acquire_type",acquireFailure,"initial_failure",originalFailure,"java_runtime",System.getProperty("java.runtime.version"),"new_AI_calls",0,"physical_audio_opened",false,"scope","Deterministic failed startup owner held across explicit retry; no actual model/device")));
  }finally{resumeOwner.countDown();service.close();executor.shutdownNow();waitFor(()->owned.stream().noneMatch(Process::isAlive),3000);}
  System.out.println("Failed-loading explicit retry: passed="+passed+",newAI=0");if(requireFixed&&!passed)throw new AssertionError("Retry not consumed by failed acquire cleanup");
 }
}
