package lab;
import java.nio.file.*;
import java.lang.management.*;
import java.util.*;
import java.util.concurrent.locks.LockSupport;
/** CPU-only scheduler diagnostic; no model, filesystem writes inside clock or audio APIs. */
public final class PacedClockProbe {
    public static void main(String[] args)throws Exception{
        Path out=Path.of(args[0]);if(Files.exists(out))throw new IllegalArgumentException("Preserve prior diagnostic");
        List<Object> runs=new ArrayList<>();
        for(String mode:new String[]{"sleep","park","park","sleep"}){
            double[] late=new double[500];long cpuBefore=cpu(),origin=System.nanoTime();
            for(int i=0;i<late.length;i++){long due=origin+(i+1)*20_000_000L,wait;while((wait=due-System.nanoTime())>0){if(mode.equals("sleep"))Thread.sleep(wait/1_000_000,(int)(wait%1_000_000));else LockSupport.parkNanos(wait);if(Thread.interrupted())throw new InterruptedException();}late[i]=Math.max(0,System.nanoTime()-due)/1e6;}
            double wall=(System.nanoTime()-origin)/1e9;List<Double> rows=Arrays.stream(late).boxed().toList();double[] sorted=late.clone();Arrays.sort(sorted);
            runs.add(Map.of("mode",mode,"late_ms",rows,"max_late_ms",sorted[499],"p99_late_ms",sorted[494],"ticks_over_20ms",Arrays.stream(late).filter(x->x>20).count(),"wall_seconds",wall,"java_cpu_one_core_pct",(cpu()-cpuBefore)/1e9/wall*100));
        }
        Map<String,Object> result=Map.of("java_runtime",System.getProperty("java.runtime.version"),"runs",runs,"physical_audio_opened",false,"scope","Alternating 10sec sleep/park/park/sleep, uncontrolled Windows workload; no hard realtime guarantee");Files.writeString(out,Json.pretty(result));System.out.println("Saved "+runs.size()+" clock segments, runtime "+System.getProperty("java.runtime.version"));
    }
    private static long cpu(){return ProcessHandle.current().info().totalCpuDuration().orElse(java.time.Duration.ZERO).toNanos();}
}
