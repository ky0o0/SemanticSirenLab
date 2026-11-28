package lab;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import java.security.*;
/** Full file clock/CPU model/result delivery path, without GUI or device APIs. */
public final class DetectionFileFlowTest {
    public static void main(String[] args)throws Exception{
        System.setProperty("lab.testMode","true");Path root=Path.of(args[0]),file=Path.of(args[1]);
        CountDownLatch finished=new CountDownLatch(1);List<WarningBackend.Score> rows=new ArrayList<>();String[] message={""};
        try(DetectionEngine engine=new DetectionEngine(root,new DetectionEngine.Listener(){public void score(WarningBackend.Score s,double seconds){rows.add(s);}public void status(String s){}public void finished(String text){message[0]=text;finished.countDown();}})){
            engine.start(file,null,false);if(!finished.await(90,TimeUnit.SECONDS))throw new AssertionError("Bounded file run did not finish");
        }
        if(message[0].contains("错误")||rows.isEmpty())throw new AssertionError("Actual file flow failed: "+message[0]);
        int gaps=0,cues=0;long last=-1;WarningState state=new WarningState(new WarningState.Config(.35,.35,2,1.5,8,.5,2));
        for(var s:rows){if(last>=0&&s.inputEndFrame()-last!=WarningBackend.HOP){gaps++;state.discontinuity();}last=s.inputEndFrame();if(state.observe(s.siren(),s.horn(),s.receivedNanos()/1_000_000).cue())cues++;}
        Map<String,Object> result=new LinkedHashMap<>();result.put("completed_file",true);result.put("backend",DetectorBackend.label());result.put("java_runtime",System.getProperty("java.runtime.version"));result.put("input_sha256",HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(file))));result.put("observed_result_rows",rows.size());result.put("context_gaps",gaps);result.put("backend_skipped",rows.get(rows.size()-1).skippedWindows());result.put("default_config_cue_events",cues);result.put("cue_scope","Actual scores/time through warning state; no music player/GUI/device in this test; not semantic accuracy");result.put("physical_audio_opened",false);
        Files.writeString(Path.of(args[2]),Json.pretty(result));System.out.println(Json.pretty(result));
        if(gaps!=0||rows.get(rows.size()-1).skippedWindows()!=0)throw new AssertionError("Measured file delivery incomplete; retained diagnostics");
    }
}
