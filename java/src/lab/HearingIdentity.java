package lab;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;
import java.util.concurrent.TimeUnit;
import java.util.function.BooleanSupplier;

/** Conservative local evidence identity, not authentication or a fresh AI measurement. */
final class HearingIdentity {
    static final String SCHEMA="hearing-identity-v1";
    static final List<String> ARTIFACTS=List.of("render.json","scores.csv","result.wav","gain.f32be","warning-active.u8","selected-cue.wav","hearing.json","hearing-timeline.json","hearing-levels.csv","music-gain-applied.f32le","01-open.wav","02-passive.wav","03-anc.wav","04-anc_music.wav","05-anc_music_ai.wav");
    record Snapshot(Map<String,String> values){
        Snapshot{values=Collections.unmodifiableMap(new TreeMap<>(values));}
        String digest()throws Exception{return bytes(Json.stringify(values).getBytes(StandardCharsets.UTF_8));}
    }
    static Snapshot capture(Path root,Path environment,Path music,WarningState.Config config,byte[] cue,HearingRun.Levels levels,HearingRun.Ducking ducking,BooleanSupplier cancelled)throws Exception{
        TreeMap<String,String> value=new TreeMap<>();value.put("schema",SCHEMA);
        value.put("environment_sha256",file(environment,cancelled));value.put("music_sha256",file(music,cancelled));value.put("cue_pcm_sha256",bytes(cue));
        try(var in=PcmTransport.open(environment)){value.put("environment_frames",Long.toString(in.getFrameLength()));}
        value.put("duration_policy","environment-exact-v1");value.put("warning",config.toString());value.put("levels",levels.toString());value.put("ducking",ducking.toString());
        boolean lite=DetectorBackend.floatLite();value.put("backend",lite?"litert-float":"tensorflow");
        value.put("java_runtime",System.getProperty("java.runtime.version")+" / "+System.getProperty("java.vm.vendor"));
        for(String relative:List.of("backend/result_runtime_identity.py","backend/detect_prepare.py","backend/preprocessing.py","backend/hearing_simulation.py","backend/startup_metrics.py","config/xm6-isolation.json","vendor/yamnet-manifest.json","vendor/yamnet/params.py","vendor/yamnet/features.py","vendor/yamnet/yamnet.py","vendor/yamnet/yamnet_class_map.csv"))textFingerprint(root,relative,value,cancelled);
        for(String relative:lite?List.of("backend/litert_detection_worker.py","backend/litert_yamnet.py"):List.of("backend/detection_worker.py","backend/yamnet_backend.py"))textFingerprint(root,relative,value,cancelled);
        if(lite){
            textFingerprint(root,".runtime/models/yamnet-h5-float.json",value,cancelled);
            Object parsed=Json.parse(Files.readString(root.resolve(".runtime/models/yamnet-h5-float.json")));
            Path model=root.resolve((String)((Map<?,?>)parsed).get("model_file")).normalize();
            if(!model.toRealPath().startsWith(root.resolve(".runtime/models").toRealPath()))throw new IOException("Model identity outside project models");
            value.put("model_sha256",file(model,cancelled));
        }else value.put("model_sha256",file(root.resolve("vendor/yamnet/yamnet.h5"),cancelled));
        for(Class<?> type:List.of(HearingIdentity.class,SimulationRender.class,HearingRun.class,WarningState.class,WarningBackend.class,WarningRuntime.class,DetectorService.class,WarningWindowBuffer.class,DetectorBackend.class,AudioEngine.class,PcmTransport.class,Json.class))classFingerprint(type,value,cancelled);
        value.put("detector_runtime",runtime(root,DetectorBackend.python(),lite?"litert-float":"tensorflow",cancelled));
        value.put("dsp_runtime",lite?runtime(root,".venv-yamnet/Scripts/python.exe","tensorflow",cancelled):value.get("detector_runtime"));
        check(cancelled);return new Snapshot(value);
    }
    private static void textFingerprint(Path root,String name,Map<String,String> values,BooleanSupplier cancelled)throws Exception{
        check(cancelled);String text=Files.readString(root.resolve(name),StandardCharsets.UTF_8).replace("\r\n","\n");values.put("text:"+name,bytes(text.getBytes(StandardCharsets.UTF_8)));
    }
    private static void classFingerprint(Class<?> type,Map<String,String> values,BooleanSupplier cancelled)throws Exception{
        check(cancelled);try(InputStream in=type.getResourceAsStream("/"+type.getName().replace('.','/')+".class")){if(in==null)throw new IOException("Missing loaded class identity");values.put("class:"+type.getName(),bytes(in.readAllBytes()));}
        for(Class<?> nested:type.getDeclaredClasses())classFingerprint(nested,values,cancelled);
    }
    private static String runtime(Path root,String python,String backend,BooleanSupplier cancelled)throws Exception{
        Path folder=root.resolve(".runtime/identity-checks");Files.createDirectories(folder);Path output=Files.createTempFile(folder,"runtime-",".json");
        Process p=null;
        try{
            p=new ProcessBuilder(root.resolve(python).toString(),"-I",root.resolve("backend/result_runtime_identity.py").toString(),backend).directory(root.toFile()).redirectErrorStream(true).redirectOutput(output.toFile()).start();
            long until=System.nanoTime()+TimeUnit.SECONDS.toNanos(20);
            while(!p.waitFor(50,TimeUnit.MILLISECONDS)){check(cancelled);if(System.nanoTime()>until)throw new IOException("Runtime identity timed out");if(Files.size(output)>65536)throw new IOException("Runtime identity too large");}
            check(cancelled);if(p.exitValue()!=0||Files.size(output)>65536)throw new IOException("Runtime identity unavailable");
            String text=Files.readString(output).trim();if(!(Json.parse(text) instanceof Map<?,?>))throw new IOException("Invalid runtime identity");return text;
        }finally{if(p!=null&&p.isAlive()){p.descendants().forEach(ProcessHandle::destroyForcibly);p.destroyForcibly();}Files.deleteIfExists(output);}
    }
    /** Only the fresh-inference caller may seal; legacy reports are never upgraded. */
    static void seal(HearingRun.Bundle bundle,Snapshot snapshot,BooleanSupplier cancelled)throws Exception{
        Path target=bundle.directory().resolve("identity.json");
        Map<String,Object> record=new LinkedHashMap<>();record.put("schema",SCHEMA);record.put("origin","fresh-model-inference");record.put("identity",snapshot.values());record.put("identity_sha256",snapshot.digest());record.put("artifacts",artifacts(bundle.directory(),cancelled));
        check(cancelled);Files.writeString(target,Json.pretty(record),StandardOpenOption.CREATE_NEW);
    }
    static boolean matches(HearingRun.Bundle bundle,Snapshot snapshot,BooleanSupplier cancelled)throws Exception{
        Path proof=bundle.directory().resolve("identity.json");if(!Files.isRegularFile(proof)||Files.size(proof)>100000)return false;
        try{
            Map<?,?> saved=(Map<?,?>)Json.parse(Files.readString(proof));
            if(!SCHEMA.equals(saved.get("schema"))||!"fresh-model-inference".equals(saved.get("origin"))||!snapshot.digest().equals(saved.get("identity_sha256"))||!snapshot.values().equals(saved.get("identity")))return false;
            return artifacts(bundle.directory(),cancelled).equals(saved.get("artifacts"));
        }catch(InterruptedException cancelledCheck){throw cancelledCheck;}catch(IOException|RuntimeException invalid){return false;}
    }
    private static Map<String,String> artifacts(Path folder,BooleanSupplier cancelled)throws Exception{
        TreeMap<String,String> result=new TreeMap<>();for(String name:ARTIFACTS){Path path=folder.resolve(name);if(!Files.isRegularFile(path)||!path.toRealPath().startsWith(folder.toRealPath()))throw new IOException("Missing result evidence");result.put(name,file(path,cancelled));}return result;
    }
    static String file(Path path,BooleanSupplier cancelled)throws Exception{
        MessageDigest digest=MessageDigest.getInstance("SHA-256");try(InputStream in=Files.newInputStream(path)){byte[] buffer=new byte[65536];int n;while((n=in.read(buffer))!=-1){check(cancelled);digest.update(buffer,0,n);}}return HexFormat.of().formatHex(digest.digest());
    }
    private static String bytes(byte[] input)throws Exception{return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(input));}
    private static void check(BooleanSupplier cancelled)throws InterruptedException{if(cancelled.getAsBoolean()||Thread.currentThread().isInterrupted())throw new InterruptedException("Identity check cancelled");}
}
