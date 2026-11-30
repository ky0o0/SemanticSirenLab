package lab;
import javax.sound.sampled.*;
import java.io.*;
import java.nio.file.*;
import java.security.*;
import java.util.*;
import java.util.concurrent.*;

/** One actual official-model file regression after capture-gate change, no UI/audio. */
public final class CaptureFileRegressionD111 {
    public static void main(String[] args)throws Exception{
        Path root=Path.of(args[0]).toAbsolutePath(),input=Path.of(args[1]).toAbsolutePath(),out=Path.of(args[2]).toAbsolutePath();
        if(Files.exists(out))throw new IOException("Preserve previous regression");Files.createDirectories(out);
        List<WarningBackend.Score> scores=new CopyOnWriteArrayList<>();List<InputLevel.Sample> levels=new CopyOnWriteArrayList<>();List<String> finished=new CopyOnWriteArrayList<>();
        long frames;try(AudioInputStream in=AudioSystem.getAudioInputStream(input.toFile())){frames=in.getFrameLength();if(frames!=88777)throw new AssertionError("Frozen short source changed");}
        long pid=-1;
        try(DetectorService models=new DetectorService(root)){
            DetectionEngine engine=new DetectionEngine(root,new DetectionEngine.Listener(){public void score(WarningBackend.Score score,double t){scores.add(score);}public void inputLevel(InputLevel.Sample s){levels.add(s);}public void status(String text){}public void finished(String text){finished.add(text);}},models);
            try{engine.start(input,null,false);CaptureEngineStudyD111.waitFor(()->!finished.isEmpty(),70000);pid=models.pid();}
            finally{engine.close();}
            if(finished.stream().anyMatch(s->s.contains("错误"))||levels.size()!=101||levels.get(100).endFrame()!=88777)throw new AssertionError("File/level regression failed: "+finished);
            List<Map<String,Object>> natural=new ArrayList<>();for(var s:scores)if(s.inputEndFrame()<=frames)natural.add(Map.of("end_frame",s.inputEndFrame(),"siren",s.siren(),"horn",s.horn()));
            Object original=Json.parse(Files.readString(root.resolve("research/data/startup-d112-r1/11-after-tensorflow/result.json")));
            @SuppressWarnings("unchecked") List<Map<String,Object>> prior=(List<Map<String,Object>>)((Map<?,?>)original).get("natural_score_rows");
            List<Map<String,Object>> expected=prior.stream().filter(x->((Number)x.get("run")).intValue()==1).toList();
            if(natural.size()!=3||expected.size()!=3)throw new AssertionError("Expected3 natural contexts");double maximum=0;
            for(int i=0;i<3;i++)for(String key:List.of("siren","horn")){if(((Number)natural.get(i).get("end_frame")).longValue()!=((Number)expected.get(i).get("end_frame")).longValue())throw new AssertionError("Window frame changed");maximum=Math.max(maximum,Math.abs(((Number)natural.get(i).get(key)).doubleValue()-((Number)expected.get(i).get(key)).doubleValue()));}
            if(maximum!=0)throw new AssertionError("Official target outputs changed: "+maximum);
            Files.writeString(out.resolve("accepted.json"),Json.pretty(Map.of("passed",true,"natural_contexts",3,"observed_all_contexts_including_padding",scores.size(),"input_level_blocks",levels.size(),
                "maximum_target_score_difference_from_saved_D112",maximum,"natural_scores",natural,"input_sha256",HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(input))),
                "physical_microphone_opened",false,"physical_output_opened",false,"actual_official_model_loaded",true)));
        }
        final long childPid=pid;if(childPid>0)CaptureEngineStudyD111.waitFor(()->!ProcessHandle.of(childPid).map(ProcessHandle::isAlive).orElse(false),3000);
        System.out.println("PASS official-model file regression:3 natural windows identical to saved baseline,101 input levels, silent");
    }
}
