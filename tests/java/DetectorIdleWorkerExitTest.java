package lab;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.atomic.*;
import java.util.function.*;

/** New boundary: a leased client is alive but no PCM is queued when its OWN
 * protocol child exits. No AI, microphone, playback or external processes. */
public final class DetectorIdleWorkerExitTest {
 static void waitFor(BooleanSupplier condition,long millis)throws Exception{
  long until=System.nanoTime()+millis*1_000_000L;
  while(!condition.getAsBoolean()&&System.nanoTime()<until)Thread.sleep(5);
  if(!condition.getAsBoolean())throw new AssertionError("Bounded protocol fixture condition timed out");
 }
 static List<String> command(){
  String cp=Arrays.stream(System.getProperty("java.class.path").split(java.io.File.pathSeparator)).map(x->Path.of(x).toAbsolutePath().toString()).collect(java.util.stream.Collectors.joining(java.io.File.pathSeparator));
  return List.of(Path.of(System.getProperty("java.home"),"bin/java.exe").toString(),"-cp",cp,"lab.FakeModelWorker","1","1","false");
 }
 static void ownChildExit(Process process,long expectedPid)throws Exception{
  if(process==null||process.pid()!=expectedPid||!process.isAlive())throw new AssertionError("Refuse process not owned by this exact fixture factory");
  process.destroyForcibly();waitFor(()->!process.isAlive(),2000);
 }
 public static void main(String[] args)throws Exception{
  System.setProperty("lab.testMode","true");System.setProperty("lab.startMuted","true");
  Path root=Path.of(args[0]),destination=Path.of(args[1]);boolean requireFixed=Boolean.parseBoolean(args[2]);
  if(Files.exists(destination))throw new IllegalArgumentException("Preserve prior fault observations");
  List<Map<String,Object>> cases=new ArrayList<>();boolean passed=true;
  for(boolean enabled:new boolean[]{true,false}){
   AtomicInteger builds=new AtomicInteger();AtomicReference<Process> launched=new AtomicReference<>();List<Process> owned=new java.util.concurrent.CopyOnWriteArrayList<>();
   DetectorService service=new DetectorService(stop->{builds.incrementAndGet();WarningRuntime runtime=new WarningRuntime(root,stop,command());var field=WarningRuntime.class.getDeclaredField("process");field.setAccessible(true);Process process=(Process)field.get(runtime);launched.set(process);owned.add(process);return runtime;});
   WarningBackend backend=null,recovered=null;long oldPid=-1;Map<String,Object> row=new LinkedHashMap<>();
   try{
    service.preload();waitFor(service::ready,5000);oldPid=service.pid();backend=new WarningBackend(root,()->false,true,service);backend.enabled(enabled);
    WarningBackend observed=backend;
    if(backend.offered()!=0)throw new AssertionError("No source input permitted in idle probe");
    row.put("optional_os_parent_metadata_matches",launched.get().toHandle().parent().map(ProcessHandle::pid).orElse(-1L)==ProcessHandle.current().pid());
    row.put("optional_os_command_metadata_available",launched.get().info().commandLine().isPresent());
    ownChildExit(launched.get(),oldPid);long tick=System.nanoTime();String polledState=service.state();
    long until=System.nanoTime()+1_200_000_000L;
    while(observed.error()==null&&System.nanoTime()<until)Thread.sleep(5);
    boolean detected=observed.error()!=null;double notice=(System.nanoTime()-tick)/1e6;
    service.retry();
    if(detected){waitFor(service::ready,5000);recovered=new WarningBackend(root,()->false,true,service);float[] pcm=new float[WarningBackend.WINDOW*2];Arrays.fill(pcm,.25f);recovered.offer(pcm,0,WarningBackend.WINDOW,0);WarningBackend next=recovered;waitFor(()->next.latest()!=null,3000);if(recovered.pid()==oldPid||recovered.latest().siren()!=.25||builds.get()!=2)throw new AssertionError("Recovery did not use one clean protocol session");}
    row.put("idle_client_enabled",enabled);row.put("queued_or_offered_windows_before_exit",0);row.put("service_polled_state_after_exit",polledState);
    row.put("client_detected_failure_without_new_input",detected);row.put("software_exit_observation_ms",notice);
    row.put("explicit_retry_started_new_fixture",builds.get()==2);row.put("recovered_fixture_payload_verified",detected);
    row.put("error",detected?observed.error():"");passed&=detected&&builds.get()==2;
   }finally{
    if(recovered!=null)recovered.close();if(backend!=null)backend.close();service.close();
    waitFor(()->owned.stream().noneMatch(Process::isAlive),3000);
   }
   row.put("owned_protocol_children_released",true);cases.add(row);
  }
  Files.createDirectories(destination.getParent());Files.writeString(destination,Json.pretty(Map.of("passed",passed,"baseline_issue_reproduced",!passed,"cases",cases,
   "new_AI_calls",0,"physical_microphone_opened",false,"physical_audio_opened",false,"scope","Own synthetic protocol child exit with active lease but empty queue; software lifecycle only, not physical device failure or warning accuracy")));
  System.out.println("Idle worker boundary: passed="+passed+",cases="+cases.size()+",newAI=0,physicalAudio=false");
  if(requireFixed&&!passed)throw new AssertionError("Idle worker exit still leaves reserved client without an error");
 }
}
