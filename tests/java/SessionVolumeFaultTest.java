package lab;
import java.lang.reflect.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;

/** Fault injection uses a virtual Python pipe, never Core Audio or actual volumes. */
public final class SessionVolumeFaultTest {
    static int checks;
    static void require(boolean ok,String why){if(!ok)throw new AssertionError(why);checks++;}
    static Process process(SessionVolume bridge)throws Exception{Field f=SessionVolume.class.getDeclaredField("process");f.setAccessible(true);return (Process)f.get(bridge);}
    static boolean rejected(CompletableFuture<?> future)throws Exception{try{future.get(2,TimeUnit.SECONDS);return false;}catch(ExecutionException|CancellationException expected){return true;}}
    static void waitReady(SessionVolume bridge)throws Exception{long until=System.nanoTime()+TimeUnit.SECONDS.toNanos(4);while(!bridge.status().contains("API ready")&&!bridge.status().contains("unavailable")&&System.nanoTime()<until)Thread.sleep(10);}
    static void exited(SessionVolume bridge)throws Exception{long until=System.nanoTime()+TimeUnit.SECONDS.toNanos(3);while(process(bridge)!=null&&process(bridge).isAlive()&&System.nanoTime()<until)Thread.sleep(10);require(process(bridge)==null||!process(bridge).isAlive(),"owned virtual helper did not exit");}
    static SessionVolume start(Path root,String mode){Path python=root.resolve(".venv-yamnet/Scripts/python.exe");if(!Files.isRegularFile(python))python=root.resolve(".venv/Scripts/python.exe");return new SessionVolume(root,List.of(python.toString(),root.resolve("tests/fixtures/session_bridge.py").toString(),mode),new SessionVolume.Policy(3000,750,1000));}
    public static void main(String[] args)throws Exception{
        Path root=Path.of(args[0]),out=Path.of(args[1]);Files.createDirectories(out);
        for(String mode:List.of("echo","reject","no-hello","stall","die","wrong-seq","large")){
            SessionVolume bridge=start(root,mode.equals("reject")?"echo":mode);
            try{
                waitReady(bridge);System.out.println(mode+": "+bridge.status());
                if(mode.equals("echo")){require(Boolean.TRUE.equals(bridge.request(Map.of("cmd","list")).get(2,TimeUnit.SECONDS).get("virtual")),"normal request");bridge.close();require(rejected(bridge.request(Map.of("cmd","list"))),"closed request accepted");}
                else if(mode.equals("reject")){require(rejected(bridge.request(Map.of("cmd","reject"))),"rejection missing");require(Boolean.TRUE.equals(bridge.request(Map.of("cmd","list")).get(2,TimeUnit.SECONDS).get("virtual")),"command rejection incorrectly poisoned transport");bridge.close();}
                else{require(rejected(bridge.request(Map.of("cmd","list"))),"fault not surfaced: "+mode);require(rejected(bridge.request(Map.of("cmd","list"))),"failed bridge accepted request: "+mode);bridge.close();}
                exited(bridge);
            }finally{bridge.close();Process child=process(bridge);if(child!=null&&child.isAlive()){child.destroyForcibly();child.waitFor(2,TimeUnit.SECONDS);}}
        }
        SessionVolume queued=start(root,"stall");try{waitReady(queued);var first=queued.request(Map.of("cmd","list"));List<CompletableFuture<?>> futures=new ArrayList<>();for(int i=0;i<80;i++)futures.add(queued.request(Map.of("cmd","heartbeat")));require(rejected(first),"stalled first request");for(var f:futures)require(rejected(f),"queued or rejected request left pending");queued.close();exited(queued);}finally{queued.close();}
        SessionVolume early=start(root,"no-hello");early.close();exited(early);
        for(String mode:List.of("no-hello","stall")){
            Process jvm=new ProcessBuilder(Path.of(System.getProperty("java.home")).resolve("bin/java.exe").toString(),"-cp",System.getProperty("java.class.path"),"lab.SessionJvmExitFixture",root.toString(),mode).redirectError(out.resolve("jvm-"+mode+".stderr").toFile()).start();
            try{
                CompletableFuture<String> first=CompletableFuture.supplyAsync(()->{try{return jvm.inputReader().readLine();}catch(java.io.IOException e){throw new CompletionException(e);}});
                long helper=Long.parseLong(first.get(5,TimeUnit.SECONDS));require(jvm.waitFor(5,TimeUnit.SECONDS)&&jvm.exitValue()==0,"child JVM did not complete bounded shutdown");
                long end=System.nanoTime()+TimeUnit.SECONDS.toNanos(2);while(ProcessHandle.of(helper).map(ProcessHandle::isAlive).orElse(false)&&System.nanoTime()<end)Thread.sleep(10);
                require(ProcessHandle.of(helper).map(p->!p.isAlive()).orElse(true),"virtual helper survived its parent JVM");
            }finally{if(jvm.isAlive())jvm.destroyForcibly();}
        }
        Files.writeString(out.resolve("faults.json"),Json.pretty(Map.of("passed",true,"checks",checks,"virtual_Core_Audio_bridge",true,"real_session_volume_changed",false,"physical_audio_opened",false,"microphone_opened",false,"production_deadlines_ms",List.of(10000,8000,20000),"short_test_deadlines_ms",List.of(3000,750,1000))));System.out.println(checks+" virtual bridge fault/queue/close checks passed");
    }
}
