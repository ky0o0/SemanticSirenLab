package lab;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.atomic.*;
import java.util.function.*;
/** Hold protocol leases deterministically so retry cannot race ahead of cleanup. */
public final class DetectorDeferredRetryTest {
 static void waitFor(BooleanSupplier b,long ms)throws Exception{long end=System.nanoTime()+ms*1_000_000L;while(!b.getAsBoolean()&&System.nanoTime()<end)Thread.sleep(5);if(!b.getAsBoolean())throw new AssertionError("Bounded deferred-retry condition timed out");}
 public static void main(String[] args)throws Exception{
  Path root=Path.of(args[0]),out=Path.of(args[1]);boolean requireFixed=Boolean.parseBoolean(args[2]);if(Files.exists(out))throw new IllegalArgumentException("Preserve earlier retry observations");
  List<Map<String,Object>> checks=new ArrayList<>();boolean passed=true;
  for(String scenario:List.of("healthy-busy","failed-busy","close-pending")){
   AtomicInteger builds=new AtomicInteger();AtomicReference<Process> owned=new AtomicReference<>();List<Process> children=new java.util.concurrent.CopyOnWriteArrayList<>();
   DetectorService service=new DetectorService(stop->{builds.incrementAndGet();WarningRuntime r=new WarningRuntime(root,stop,DetectorServiceTest.command(1,1,false));var f=WarningRuntime.class.getDeclaredField("process");f.setAccessible(true);Process p=(Process)f.get(r);owned.set(p);children.add(p);return r;});
   DetectorService.Lease lease=null;boolean result=false;
   try{
    service.preload();waitFor(service::ready,5000);lease=service.acquire(()->false);long pid=service.pid();
    if(!scenario.equals("healthy-busy")){Process p=owned.get();if(p.pid()!=pid)throw new AssertionError("Not exact own factory process");p.destroyForcibly();waitFor(()->!p.isAlive(),2000);if(!service.state().equals("failed"))throw new AssertionError("Failure not visible after JVM process exit");}
    service.retry();service.retry();if(builds.get()!=1)throw new AssertionError("Retry stole a reserved model before cleanup");
    if(scenario.equals("close-pending"))service.close();
    service.release(lease,scenario.equals("healthy-busy"));lease=null;
    if(scenario.equals("failed-busy")){
     long until=System.nanoTime()+1_200_000_000L;while(!service.ready()&&System.nanoTime()<until)Thread.sleep(5);
     result=service.ready()&&builds.get()==2&&service.pid()!=pid;
    }else if(scenario.equals("healthy-busy"))result=service.ready()&&builds.get()==1&&service.pid()==pid;
    else result=service.state().equals("closed")&&builds.get()==1;
    checks.add(Map.of("scenario",scenario,"passed",result,"factory_builds",builds.get(),"state_after_release",service.state()));passed&=result;
   }finally{if(lease!=null)service.release(lease,false);service.close();waitFor(()->children.stream().noneMatch(Process::isAlive),3000);}
  }
  Files.createDirectories(out.getParent());Files.writeString(out,Json.pretty(Map.of("passed",passed,"checks",checks,"java_runtime",System.getProperty("java.runtime.version"),"new_AI_calls",0,"physical_audio_opened",false,"scope","Own protocol worker and manually held leases; no actual model/microphone/playback")));
  System.out.println("Deferred explicit retry: passed="+passed+",cases=3,newAI=0");if(requireFixed&&!passed)throw new AssertionError("Explicit failed-model retry lost during cleanup");
 }
}
