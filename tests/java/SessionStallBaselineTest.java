package lab;
import java.lang.reflect.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;

/** Pre-D97 evidence, explicitly virtual helper with no Core Audio or volume APIs. */
public final class SessionStallBaselineTest {
    static Object field(Object o,String name)throws Exception{Field f=o.getClass().getDeclaredField(name);f.setAccessible(true);return f.get(o);}
    public static void main(String[] args)throws Exception{
        Path folder=Path.of(args[0]);Files.createDirectories(folder.resolve("scripts"));
        Files.writeString(folder.resolve("scripts/audio_sessions.ps1"),"param([int]$ParentId,[string]$Journal)\n[Console]::WriteLine('{\"ready\":true}')\n[Console]::Out.Flush()\n$null=[Console]::In.ReadLine()\nStart-Sleep -Seconds 60\n");
        SessionVolume bridge=new SessionVolume(folder);Process child=null;
        try{
            long until=System.nanoTime()+TimeUnit.SECONDS.toNanos(12);while(!(bridge.status().contains("API ready"))&&System.nanoTime()<until)Thread.sleep(20);
            if(!bridge.status().contains("API ready"))throw new AssertionError("Fixture never ready: "+bridge.status());child=(Process)field(bridge,"process");
            boolean timeout=false;String cause="";try{bridge.request(Map.of("cmd","list")).get(10,TimeUnit.SECONDS);}catch(ExecutionException e){cause=e.getCause().toString();timeout=e.getCause() instanceof TimeoutException||cause.contains("deadline");}
            bridge.close();long observation=args.length>1?Long.parseLong(args[1]):250;long began=System.nanoTime();Thread.sleep(observation);
            boolean stuck=child.isAlive()&&!((ExecutorService)field(bridge,"io")).isTerminated();
            boolean expected=args.length<3||Boolean.parseBoolean(args[2]);
            Files.writeString(folder.resolve("observation.json"),Json.pretty(Map.of("virtual_helper_no_Core_Audio",true,"request_failed_by_deadline",timeout,"failure_cause",cause,"helper_and_io_still_alive_after_close",stuck,"observation_after_close_ms",(System.nanoTime()-began)/1e6,"physical_audio_opened",false,"microphone_opened",false,"native_watchdog_not_emulated",true,"expected_stuck",expected)));
            if(!timeout||stuck!=expected)throw new AssertionError("Unexpected bounded cleanup outcome");System.out.println("Expected stuck="+expected+", observed="+stuck+" after "+observation+" ms; virtual pipe only");
        }finally{bridge.close();if(child==null)child=(Process)field(bridge,"process");if(child!=null&&child.isAlive()){child.descendants().forEach(ProcessHandle::destroyForcibly);child.destroyForcibly();child.waitFor(3,TimeUnit.SECONDS);}}
    }
}
