package lab;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
/** Reproducible silent tests of actual detector, PCM gain and state/cleanup. */
final class DetectionSelfTest {
    private static int checks;
    private static void check(boolean pass,String name){if(!pass)throw new AssertionError(name);checks++;System.out.println("PASS "+name);}
    static void run(Path root,Path file)throws Exception{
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
            a.armed(true);check(!a.armed(),"test mode cannot arm output");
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
        if(file!=null){
            CountDownLatch done=new CountDownLatch(1);String[] finish={""};
            DetectionEngine e=new DetectionEngine(root,new DetectionEngine.Listener(){public void score(WarningBackend.Score x,double t){synchronized(results){results.add(x);}}public void status(String text){System.out.println(text);}public void finished(String text){finish[0]=text;done.countDown();}});
            try{e.start(file,null,false);check(done.await(40,TimeUnit.SECONDS),"paced recorded-file finishes within bound");check(!e.running()&&!finish[0].contains("错误"),"file input closes without error");check(results.size()>1,"file produced measured model windows");}finally{e.close();}
        }
        List<Double> times=results.stream().map(WarningBackend.Score::modelMs).sorted().toList();
        Map<String,Object> report=new LinkedHashMap<>();report.put("passed",true);report.put("checks",checks);report.put("actual_windows",times.size());report.put("model_ms_mean",times.stream().mapToDouble(Double::doubleValue).average().orElse(0));report.put("model_ms_max",times.get(times.size()-1));report.put("physical_output_opened",false);report.put("microphone_opened",false);report.put("accuracy_metrics","not measured: no verified labels");
        Path out=root.resolve("research/detection-v05-self-test.json");Files.writeString(out,Json.pretty(report));System.out.println(Json.pretty(report));
    }
}
