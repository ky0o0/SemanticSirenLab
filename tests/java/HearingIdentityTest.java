package lab;
import java.nio.file.*;
import java.util.*;

/** Integrity unit fixtures only. No model, audio device, or last-result pointer. */
public final class HearingIdentityTest {
    static int checks;
    static void require(boolean value,String message){if(!value)throw new AssertionError(message);checks++;}
    public static void main(String[] args)throws Exception{
        Path root=Path.of(args[0]),folder=Path.of(args[1]);Files.createDirectories(folder);
        Path artifacts=folder.resolve("unit-fixture-not-inference");Files.createDirectory(artifacts);
        for(String name:HearingIdentity.ARTIFACTS)Files.writeString(artifacts.resolve(name),"unit fixture only: "+name);
        var bundle=new HearingRun.Bundle(artifacts,List.of(),Map.of(),Map.of());
        TreeMap<String,String> fields=new TreeMap<>();for(String key:List.of("environment_sha256","music_sha256","cue_pcm_sha256","warning","levels","ducking","environment_frames","duration_policy","backend","model_sha256","class:controller","text:dsp","detector_runtime","dsp_runtime"))fields.put(key,"same");
        var snapshot=new HearingIdentity.Snapshot(fields);
        require(!HearingIdentity.matches(bundle,snapshot,()->false),"legacy must remain previous");
        HearingIdentity.seal(bundle,snapshot,()->false);
        require(HearingIdentity.matches(bundle,snapshot,()->false),"identical evidence");
        for(String key:fields.keySet()){var changed=new TreeMap<>(fields);changed.put(key,"changed");require(!HearingIdentity.matches(bundle,new HearingIdentity.Snapshot(changed),()->false),"reject changed "+key);}
        for(String name:HearingIdentity.ARTIFACTS){Path file=artifacts.resolve(name);byte[] original=Files.readAllBytes(file);Files.writeString(file,"corrupted");require(!HearingIdentity.matches(bundle,snapshot,()->false),"reject corrupt "+name);Files.write(file,original);}
        Path proof=artifacts.resolve("identity.json");byte[] original=Files.readAllBytes(proof);
        for(String invalid:List.of("null","[]","{", "{}")){Files.writeString(proof,invalid);require(!HearingIdentity.matches(bundle,snapshot,()->false),"reject malformed proof");}Files.write(proof,original);
        Path missing=artifacts.resolve("scores.csv");byte[] saved=Files.readAllBytes(missing);Files.delete(missing);require(!HearingIdentity.matches(bundle,snapshot,()->false),"reject missing score evidence");Files.write(missing,saved);
        boolean cancelled=false;try{HearingIdentity.matches(bundle,snapshot,()->true);}catch(InterruptedException expected){cancelled=true;}require(cancelled,"cancel integrity scan");
        boolean preserved=false;try{HearingIdentity.seal(bundle,snapshot,()->false);}catch(FileAlreadyExistsException expected){preserved=true;}require(preserved&&Arrays.equals(original,Files.readAllBytes(proof)),"never replace identity");
        if(args.length<4){Files.writeString(folder.resolve("identity-tests.json"),Json.pretty(Map.of("checks",checks,"passed",true,"runtime_capture_tested",false,"new_model_inference",0,"physical_audio_opened",false,"microphone_opened",false,"unit_fixture_is_real_inference",false)));System.out.println(checks+" integrity checks passed; optional prepared WAVs not supplied");return;}
        Path env=Path.of(args[2]),music=Path.of(args[3]);
        var config=new WarningState.Config(.2,.2,1,1,3,.5,2);var levels=new HearingRun.Levels(75,65,65);var duck=HearingRun.Ducking.fixed();byte[] cue=new byte[400];
        var actual=HearingIdentity.capture(root,env,music,config,cue,levels,duck,()->false);
        require(actual.values().keySet().stream().anyMatch(k->k.contains("WarningRuntime"))&&actual.values().keySet().stream().anyMatch(k->k.contains("DetectorService")),"persistent runtime/service code included in cache identity");
        require(actual.values().containsKey("text:backend/startup_metrics.py"),"new worker dependency included in identity");
        require(actual.equals(HearingIdentity.capture(root,env,music,config,cue,levels,duck,()->false)),"repeat runtime identity stable");
        Ui.language="ja";Ui.dark=!Ui.dark;require(actual.equals(HearingIdentity.capture(root,env,music,config,cue,levels,duck,()->false)),"language and theme excluded");
        require(!actual.equals(HearingIdentity.capture(root,env,music,new WarningState.Config(.21,.2,1,1,3,.5,2),cue,levels,duck,()->false)),"actual config changed");
        cue[0]=1;require(!actual.equals(HearingIdentity.capture(root,env,music,config,cue,levels,duck,()->false)),"actual cue changed");cue[0]=0;
        require(!actual.equals(HearingIdentity.capture(root,env,music,config,cue,new HearingRun.Levels(76,65,65),duck,()->false)),"actual SPL changed");
        require(!actual.equals(HearingIdentity.capture(root,env,music,config,cue,levels,new HearingRun.Ducking("adaptive",3,20,.005),()->false)),"actual controller changed");
        Files.writeString(folder.resolve("identity-tests.json"),Json.pretty(Map.of("checks",checks,"passed",true,"new_model_inference",0,"physical_audio_opened",false,"microphone_opened",false,"unit_fixture_is_real_inference",false,"runtime_snapshot",actual.values())));
        System.out.println(checks+" identity checks passed; no AI or audio devices");
    }
}
