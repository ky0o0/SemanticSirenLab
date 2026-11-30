package lab;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;
import java.util.function.BooleanSupplier;

/** Two predeclared new-source file studies; no playback/mic, preserve user's saved pointers. */
public final class JapaneseControlRunner {
    static String sha(byte[] b)throws Exception{return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));}
    public static void main(String[] args)throws Exception{
        System.setProperty("lab.testMode","true");System.setProperty("lab.startMuted","true");
        Path root=Path.of(args[0]),environment=Path.of(args[1]),music=Path.of(args[2]),output=Path.of(args[3]);
        if(DetectorBackend.floatLite())throw new IllegalArgumentException("R98 requires original Keras");
        if(Files.exists(output))throw new FileAlreadyExistsException("Preserve existing source run");Files.createDirectories(output);Ui.initialize(root);
        byte[] cue=WarningAudio.builtinCue();long until=System.nanoTime()+300_000_000_000L;BooleanSupplier cancelled=()->System.nanoTime()>until;
        Path pointer=root.resolve(".runtime/simulations/last-result.txt"),hearingPointer=pointer.resolveSibling("last-hearing.txt");
        byte[] original=Files.exists(pointer)?Files.readAllBytes(pointer):null,oldHearing=Files.exists(hearingPointer)?Files.readAllBytes(hearingPointer):null;
        if(original!=null&&original.length>128||oldHearing!=null&&oldHearing.length>128)throw new IllegalArgumentException("Invalid bounded pointer");
        Map<String,Object> journal=new LinkedHashMap<>();journal.put("last_result_base64",original==null?null:Base64.getEncoder().encodeToString(original));journal.put("last_hearing_base64",oldHearing==null?null:Base64.getEncoder().encodeToString(oldHearing));journal.put("physical_audio_opened",false);Files.writeString(output.resolve("pointer-before.json"),Json.pretty(journal),StandardOpenOption.CREATE_NEW);
        SimulationRender.Result result=null;
        try{result=SimulationRender.run(root,environment,music,new WarningState.Config(.2,.2,1,1.5,8,.5,2),cue,.1,.1,cancelled,text->{});}
        finally{
            byte[] now=Files.exists(pointer)?Files.readAllBytes(pointer):null;
            if(!Arrays.equals(now,original)){
                if(result==null||!new String(now,java.nio.charset.StandardCharsets.UTF_8).trim().equals(result.report().getParent().getFileName().toString()))throw new IllegalStateException("Unexpected pointer changed; preserve evidence, do not overwrite");
                if(original==null)Files.delete(pointer);else{Path stage=pointer.resolveSibling("r98-pointer-"+UUID.randomUUID()+".partial");Files.write(stage,original,StandardOpenOption.CREATE_NEW);try{Files.move(stage,pointer,StandardCopyOption.REPLACE_EXISTING,StandardCopyOption.ATOMIC_MOVE);}catch(AtomicMoveNotSupportedException e){Files.move(stage,pointer,StandardCopyOption.REPLACE_EXISTING);}}
            }
        }
        var bundle=HearingRun.calculate(root,result,environment,music,new HearingRun.Levels(75,65,65),HearingRun.Ducking.fixed(),cancelled,text->{},false);
        if(!Arrays.equals(original,Files.exists(pointer)?Files.readAllBytes(pointer):null)||!Arrays.equals(oldHearing,Files.exists(hearingPointer)?Files.readAllBytes(hearingPointer):null))throw new AssertionError("Research changed user's saved pointers");
        Files.writeString(output.resolve("generation.json"),Json.pretty(Map.of("complete",true,"fresh_result_relative_directory",root.relativize(bundle.directory()).toString().replace('\\','/'),"new_AI_windows",result.windows(),"cues",result.cues(),"frames",result.frames(),"builtin_cue_pcm_sha256",sha(cue),"pointers_preserved",true,"physical_audio_opened",false,"microphone_opened",false)),StandardOpenOption.CREATE_NEW);
        System.out.println("Actual R98 source: "+result.windows()+" windows, "+result.cues()+" cues, pointers restored, no physical audio");
    }
}
