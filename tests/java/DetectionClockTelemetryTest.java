package lab;
import java.util.*;
import java.nio.file.*;
/** Fresh JVM per mode: first native-probe overhead, without any audio or model. */
public final class DetectionClockTelemetryTest {
    public static void main(String[] args)throws Exception{
        String mode=args[0];Path output=Path.of(args[1]);if(Files.exists(output))throw new IllegalArgumentException("Preserve prior clock probe results");List<Double> late=new ArrayList<>(),cost=new ArrayList<>();
        try(SystemCpuSampler sampler=new SystemCpuSampler()){
            if(mode.equals("async"))sampler.start();else if(!mode.equals("inline"))throw new IllegalArgumentException("inline or async");long origin=System.nanoTime();
            for(int tick=1;tick<=150;tick++){long due=origin+tick*20_000_000L,now;while((now=System.nanoTime())<due){long wait=due-now;Thread.sleep(wait/1_000_000,(int)(wait%1_000_000));}late.add(Math.max(0,System.nanoTime()-due)/1e6);if(mode.equals("inline")&&tick==50){long start=System.nanoTime();SystemCpuSampler.probe();cost.add((System.nanoTime()-start)/1e6);}}
            sampler.close();if(mode.equals("async"))for(var s:sampler.snapshot())cost.add(s.milliseconds());
        }
        Map<String,Object> report=new LinkedHashMap<>();report.put("mode",mode);report.put("clock_ticks",late.size());report.put("late_over_20ms",late.stream().filter(x->x>20).count());report.put("maximum_input_late_ms",late.stream().mapToDouble(Double::doubleValue).max().orElse(0));report.put("cpu_probe_ms",cost);report.put("no_model_or_audio_devices",true);Files.createDirectories(output.getParent());Files.writeString(output,Json.pretty(report));System.out.println(Json.pretty(report));
    }
}
