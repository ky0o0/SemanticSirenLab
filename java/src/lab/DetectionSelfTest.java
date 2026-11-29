package lab;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
/** Reproducible silent tests of actual detector, PCM gain and state/cleanup. */
final class DetectionSelfTest {
    private static int checks;
    private static void check(boolean pass,String name){if(!pass)throw new AssertionError(name);checks++;System.out.println("PASS "+name);}
    static void run(Path root,Path file)throws Exception{
        checks=0;
        System.setProperty("lab.testMode","true");
        WarningState s=new WarningState(new WarningState.Config(.35,.35,2,1.5,8,.5,2));
        check(!s.observe(.7,0,0).active(),"confirmation rejects single window");
        check(s.observe(.7,0,480).cue(),"confirmed onset cues once");
        check(Math.abs(s.factor(630)-.5)<1e-9,"duck reaches original baseline 50 percent");
        check(!s.observe(.9,0,960).cue()&&s.factor(1000)==.5,"continuous positives do not retrigger or multiply");
        check(s.observe(.25,0,1400).active(),"hysteresis avoids pumping near threshold");
        s.observe(0,0,2000);check(s.observe(0,0,3440).active(),"release hold");
        check(!s.observe(0,0,3920).active(),"low windows release warning");
        check(Math.abs(s.factor(4920)-.75)<1e-9&&s.factor(5920)==1,"linear smooth baseline restoration");
        s.observe(0,.8,6000);check(!s.observe(0,.8,6480).cue()&&s.active(),"cooldown blocks repeated cue but still ducks");
        s.end(7000);check(s.factor(9000)==1,"stop restores baseline");
        check(WarningAudio.scale((short)10000,.1,.5)==500,"actual PCM scaling");
        try(WarningAudio a=new WarningAudio()){
            a.armed(false);check(!a.armed(),"explicit mute keeps this self-test silent");
            a.cue(WarningAudio.builtinCue(),()->{throw new AssertionError("output opened");},()->{});
            check(a.cueRequests()==1&&a.cuePlayed()==0,"silent cue never opens playback device");
            a.music(DetectionWindow.createTestMusic(root),()->.5);Thread.sleep(250);
            check(a.musicFrames()>0&&a.appliedFactor()==.5,"real silent music PCM processing");a.stopMusic();Thread.sleep(100);check(!a.musicPlaying(),"music stop");
        }
        List<WarningBackend.Score> results=new ArrayList<>();long pid;
        try(WarningBackend b=new WarningBackend(root,()->false)){
            pid=b.pid();b.offer(new float[WarningBackend.WINDOW*2],0,WarningBackend.WINDOW,0);
            long until=System.nanoTime()+5_000_000_000L;while(b.latest()==null&&b.error()==null&&System.nanoTime()<until)Thread.sleep(10);
            check(b.error()==null&&b.latest()!=null,"official YD01 model handshake and real silence inference");results.add(b.latest());b.enabled(false);check(b.latest()==null,"echo gate discards old scores");b.enabled(true);check(b.latest()==null,"fresh context required after echo gate");
        }
        Thread.sleep(200);check(ProcessHandle.of(pid).isEmpty()||!ProcessHandle.of(pid).get().isAlive(),"official worker process released");
        String inputDigest=null;boolean inputUnchanged=true;
        if(file!=null){
            try(var header=javax.sound.sampled.AudioSystem.getAudioInputStream(file.toFile())){double duration=header.getFrameLength()/header.getFormat().getFrameRate();if(!Double.isFinite(duration)||duration<=0||duration>600)throw new IllegalArgumentException("File test requires a known duration of 0..600 seconds");}
            inputDigest=sha(file);
            CountDownLatch done=new CountDownLatch(1);String[] finish={""};
            DetectionEngine e=new DetectionEngine(root,new DetectionEngine.Listener(){public void score(WarningBackend.Score x,double t){synchronized(results){results.add(x);}}public void status(String text){System.out.println(text);}public void finished(String text){finish[0]=text;done.countDown();}});
            try{e.start(file,null,false);double seconds;try(var header=javax.sound.sampled.AudioSystem.getAudioInputStream(file.toFile())){seconds=header.getFrameLength()/header.getFormat().getFrameRate();}check(done.await((long)Math.ceil(seconds)+70,TimeUnit.SECONDS),"paced recorded-file finishes within duration plus bounded startup");check(!e.running()&&!finish[0].contains("错误"),"file input closes without error");check(results.size()>1,"file produced measured model windows");}finally{e.close();}
            inputUnchanged=inputDigest.equals(sha(file));if(!inputUnchanged)throw new AssertionError("Input file changed during the test; measurements remain unpublished");
        }
        List<Double> times=results.stream().map(WarningBackend.Score::modelMs).sorted().toList();
        Map<String,Object> report=new LinkedHashMap<>();report.put("passed",true);report.put("checks",checks);report.put("actual_windows",times.size());report.put("model_ms_mean",times.stream().mapToDouble(Double::doubleValue).average().orElse(0));report.put("model_ms_max",times.get(times.size()-1));report.put("physical_output_opened",false);report.put("microphone_opened",false);report.put("accuracy_metrics","not measured: no verified labels");
        // Each run is immutable and user-selected audio measurements stay private.
        boolean publicSource=file==null;
        if(file!=null){Map<?,?> manifest=(Map<?,?>)Json.parse(Files.readString(root.resolve("samples/dataset/manifest.json")));for(Object item:(List<?>)manifest.get("clips"))if(inputDigest.equals(((Map<?,?>)item).get("sha256")))publicSource=true;}
        report.put("input_sha256",inputDigest);report.put("input_unchanged",inputUnchanged);report.put("input_kind",file==null?"digital silence only":"one silence window plus actual file windows; final context may contain explicitly labelled zero padding");
        Path out=root.resolve("experiments/detection-self-test-"+System.currentTimeMillis());Files.createDirectory(out);
        Files.writeString(out.resolve("research-policy.json"),Json.pretty(Map.of("public_export_allowed",publicSource,"reason","Only digital-silence or registered-hash source measurements can be published")));
        Files.writeString(out.resolve("summary.json"),Json.pretty(report));System.out.println(Json.pretty(report));
    }
    private static String sha(Path file)throws Exception{var digest=java.security.MessageDigest.getInstance("SHA-256");try(var input=Files.newInputStream(file)){byte[] buffer=new byte[65536];for(int count;(count=input.read(buffer))>=0;)if(count>0)digest.update(buffer,0,count);}return HexFormat.of().formatHex(digest.digest());}
}
