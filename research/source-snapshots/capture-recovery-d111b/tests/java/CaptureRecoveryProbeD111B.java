package lab;
import java.nio.file.*;
import java.util.*;

/** Controlled read spans both cue callbacks/tail. No AI and no real devices. */
public final class CaptureRecoveryProbeD111B {
    public static void main(String[] args)throws Exception{
        Path root=Path.of(args[0]).toAbsolutePath(),out=Path.of(args[1]).toAbsolutePath();String mode=args[2];Files.createDirectories(out);
        try(DetectorService models=new DetectorService(cancel->new WarningRuntime(root,cancel,CaptureEngineStudyD111.command(out.resolve("worker.csv"),0)))){
            models.preload();CaptureEngineStudyD111.waitFor(models::ready,3000);
            var source=new CaptureEngineStudyD111.Scenario("stall-complete-gate-"+mode,44100,1,0,0,0,30);
            var s=CaptureEngineStudyD111.run(root,models,source,2100,false);
            Files.writeString(out.resolve("scenario.json"),Json.pretty(s.result()));
            CaptureEngineStudyD111.check(s.gateUntil>0&&!s.levels.isEmpty(),"Controlled cue did not run");
            double firstRead=((Number)s.nativeReads.get(0).get("read_complete_elapsed_ms")).doubleValue();double tail=(s.gateUntil-s.origin)/1e6;
            CaptureEngineStudyD111.check(firstRead>tail,"Read did not span the completed gate");
            CaptureEngineStudyD111.check(s.levels.stream().noneMatch(r->Boolean.TRUE.equals(r.get("suppressed"))),"A suppressed read completion occurred; precondition not met");
            CaptureEngineStudyD111.check(((Number)s.levels.get(s.levels.size()-1).get("end_frame")).longValue()>44100*1.8,"Not enough input after gate");
            if(mode.equals("baseline")){
                CaptureEngineStudyD111.check(Boolean.FALSE.equals(s.backendBeforeStop.get("enabled")),"Baseline was not stuck disabled");
                CaptureEngineStudyD111.check(((Number)s.backendBeforeStop.get("offered")).longValue()==0&&s.scores.isEmpty(),"Baseline produced a context despite hypothesis");
            }else{
                CaptureEngineStudyD111.check(Boolean.TRUE.equals(s.backendBeforeStop.get("enabled")),"Backend did not recover");
                CaptureEngineStudyD111.check(((Number)s.backendBeforeStop.get("offered")).longValue()>=2&&s.scores.size()>=2,"Recovered capture did not produce fresh contexts");
            }
            Map<String,Object> accepted=new LinkedHashMap<>();accepted.put("passed",true);accepted.put("mode",mode);accepted.put("baseline_failure_reproduced",mode.equals("baseline"));
            accepted.put("published_marker_measurements",s.scores.size());accepted.put("first_read_elapsed_ms",firstRead);accepted.put("actual_gate_tail_elapsed_ms",tail);
            accepted.put("backend_before_stop",s.backendBeforeStop);accepted.put("production_engine_class_sha256",CaptureEngineStudyD111.sha(DetectionEngine.class));
            accepted.put("AI_model_loaded",false);accepted.put("physical_microphone_opened",false);accepted.put("physical_output_opened",false);
            Files.writeString(out.resolve("accepted.json"),Json.pretty(accepted));
            System.out.println("PASS controlled gate-span "+mode+"; virtual PCM/marker instrument only");
        }
    }
}
