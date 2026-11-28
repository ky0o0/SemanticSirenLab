package lab;
import java.util.*;
/** Forces GC only in this tiny instrumentation test, never in the actual audio benchmark. */
public final class GcTelemetryTest {
    public static void main(String[] args)throws Exception{
        try(GcTelemetry telemetry=new GcTelemetry()){
            byte[] temporary=new byte[2*1024*1024];temporary[0]=1;temporary=null;System.gc();long until=System.nanoTime()+3_000_000_000L;
            while(telemetry.snapshot().isEmpty()&&System.nanoTime()<until)Thread.sleep(10);
            var events=telemetry.snapshot();if(events.isEmpty()||telemetry.malformed()!=0)throw new AssertionError("Actual JMX GC notification not received");
            for(var e:events)if(e.endUptimeMs()<e.startUptimeMs()||e.durationMs()<0)throw new AssertionError("Invalid GC timing");
            System.out.println(Json.pretty(Map.of("passed",true,"actual_gc_notifications",events.size(),"scope","instrumentation only; explicit GC here is not an audio performance result","no_model_or_audio_devices",true)));
        }
    }
}
