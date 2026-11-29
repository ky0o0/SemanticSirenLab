package lab;
import java.nio.file.*;
import java.util.*;
import java.util.List;

/** Re-render one actual saved inference; never creates a classifier process. */
public final class AdaptiveRenderFixture {
    public static void main(String[] args)throws Exception{
        System.setProperty("lab.testMode","true");System.setProperty("lab.startMuted","true");Path root=Path.of(args[0]),source=Path.of(args[1]),environment=Path.of(args[2]),music=Path.of(args[3]),output=Path.of(args[4]);Ui.initialize(root);Files.createDirectories(output);
        Map<?,?> metadata=(Map<?,?>)Json.parse(Files.readString(source.resolve("render.json"))),settings=(Map<?,?>)metadata.get("settings");
        verifySource(metadata,"environment_sha256",environment);verifySource(metadata,"music_sha256",music);
        var config=new WarningState.Config(number(settings,"siren"),number(settings,"horn"),(int)number(settings,"confirm"),number(settings,"hold"),number(settings,"cooldown"),number(settings,"duck"),number(settings,"restore"));List<SimulationRender.Event> events=new ArrayList<>();
        List<String> lines=Files.readAllLines(source.resolve("scores.csv"));for(String row:lines.subList(1,lines.size()))if(!row.isBlank()){String[] c=row.split(",");long context=Long.parseLong(c[0]),frame=Long.parseLong(c[1]);var score=new WarningBackend.Score(context,Double.parseDouble(c[4]),0,1,Double.parseDouble(c[6]),Double.parseDouble(c[7]),Double.parseDouble(c[2]),Double.parseDouble(c[3]),0,Long.parseLong(c[8]),Double.parseDouble(c[5]));events.add(new SimulationRender.Event(frame,score));}
        byte[] cue=WarningAudio.readPcm(source.resolve("selected-cue.wav"),2);List<String> checks=new ArrayList<>();
        for(String mode:List.of("fixed","adaptive")){
            Path folder=output.resolve(mode);var result=SimulationRender.mix(folder,environment,music,((Number)metadata.get("environment_frames")).longValue(),events,config,cue,.1,.1,()->false);Files.copy(source.resolve("scores.csv"),folder.resolve("scores.csv"));
            if(Files.mismatch(source.resolve("gain.f32be"),folder.resolve("gain.f32be"))!=-1||Files.mismatch(source.resolve("result.wav"),result.wav())!=-1)throw new AssertionError("Fixed Java control PCM changed while adding actual active-state evidence");
            @SuppressWarnings("unchecked") Map<String,Object> meta=(Map<String,Object>)Json.parse(Files.readString(folder.resolve("render.json")));meta.put("score_origin","Replayed exact saved real inference CSV; zero new model calls, not an independent recording");meta.put("new_inference_calls",0);Files.writeString(folder.resolve("score-provenance.json"),Json.pretty(Map.of("score_origin",meta.get("score_origin"),"new_inference_calls",0,"source_csv_sha256",HexFormat.of().formatHex(java.security.MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(source.resolve("scores.csv")))))));
            HearingRun.Bundle bundle=HearingRun.calculate(root,result,environment,music,new HearingRun.Levels(75,65,65),new HearingRun.Ducking(mode,3,20,.005),()->false,text->{},false);
            if(mode.equals("fixed")){for(Path file:bundle.files())if(Files.mismatch(file,source.resolve(file.getFileName()))!=-1)throw new AssertionError("Fixed hearing PCM differs: "+file.getFileName());checks.add("fixed Java gain/result and all five hearing WAVs remain byte-identical to saved actual baseline");}
            if(bundle.frames()!=((Number)metadata.get("environment_frames")).longValue())throw new AssertionError("Adaptive changed duration");checks.add(mode+" result uses actual saved scores and Java active mask, exact environment duration; no pointer overwrite");
        }
        Files.writeString(output.resolve("fixture.json"),Json.pretty(Map.of("passed",true,"checks",checks,"new_inference_calls",0,"actual_saved_source_windows",events.size(),"physical_audio_opened",false,"microphone_opened",false,"java_runtime",System.getProperty("java.runtime.version"))));System.out.println("PASS cached actual inference fixture: fixed bit-identical and adaptive generated; zero new AI");
    }
    static double number(Map<?,?> data,String key){return((Number)data.get(key)).doubleValue();}
    static void verifySource(Map<?,?> metadata,String key,Path file)throws Exception{String expected=Objects.toString(metadata.get(key),"");String actual=HexFormat.of().formatHex(java.security.MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(file)));if(!expected.matches("[0-9a-f]{64}")||!expected.equals(actual))throw new IllegalArgumentException("Saved inference source mismatch: "+key);}
}
