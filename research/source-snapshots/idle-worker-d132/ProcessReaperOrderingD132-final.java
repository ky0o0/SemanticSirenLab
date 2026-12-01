package lab;
import java.nio.file.*;
import java.util.*;
/** Investigate OS handle vs JVM Process exit publication; own fixture only. */
public final class ProcessReaperOrderingD132 {
 public static void main(String[] args)throws Exception{
  Path root=Path.of(args[0]),destination=Path.of(args[1]);if(Files.exists(destination))throw new IllegalArgumentException("Preserve prior observations");List<Map<String,Object>> rows=new ArrayList<>();
  for(int i=0;i<5;i++){
   List<String> command=new ArrayList<>(DetectorServiceTest.command(1,1,false));command.set(3,"lab.FakeModelLauncher");
   WarningRuntime runtime=new WarningRuntime(root,()->false,command);var field=WarningRuntime.class.getDeclaredField("process");field.setAccessible(true);Process owned=(Process)field.get(runtime);runtime.warm();List<ProcessHandle> children=owned.descendants().toList();
   try{
    ProcessHandle handle=owned.toHandle();owned.destroyForcibly();long start=System.nanoTime(),until=start+2_000_000_000L;
    while(handle.isAlive()&&System.nanoTime()<until)Thread.onSpinWait();
    boolean handleAlive=handle.isAlive(),processAlive=owned.isAlive();double first=(System.nanoTime()-start)/1e6;
    while(owned.isAlive()&&System.nanoTime()<until)Thread.sleep(1);
    if(handle.isAlive()||owned.isAlive())throw new AssertionError("Own fixture process did not exit");
    rows.add(Map.of("repeat",i+1,"handle_alive_at_first_observation",handleAlive,"process_alive_at_same_observation",processAlive,
      "handle_dead_process_alive_mismatch",!handleAlive&&processAlive,"first_observation_ms",first,"both_dead_observed_ms",(System.nanoTime()-start)/1e6));
   }finally{runtime.close();long until=System.nanoTime()+3_000_000_000L;while(children.stream().anyMatch(ProcessHandle::isAlive)&&System.nanoTime()<until)Thread.sleep(5);if(owned.isAlive()||children.stream().anyMatch(ProcessHandle::isAlive))throw new AssertionError("Own launcher/interpreter leaked");}
  }
  Files.createDirectories(destination.getParent());Files.writeString(destination,Json.pretty(Map.of("passed",true,"observations",rows,"new_AI_calls",0,"physical_audio_opened",false,"scope","Separate OS handle and JVM Process exit visibility; own protocol fixtures, not App crash statistics or worker detection latency")));
  System.out.println("Saved5 owned-process exit-order observations; no AI/audio");
 }
}
