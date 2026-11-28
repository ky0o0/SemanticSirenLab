package lab;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
final class LifecycleTest {
    static void run(Path root)throws Exception{
        Path fallback=root.resolve(".runtime/test-fixtures/results-fallback-"+UUID.randomUUID());
        Path exported=fallback.resolve("research/data/run/summary.json"),local=fallback.resolve("experiments/run/summary.json");
        Files.createDirectories(exported.getParent());Files.createDirectories(local.getParent());
        String measured=Files.readString(root.resolve("tests/fixtures/measured-one-minute-summary.json"));
        Files.writeString(exported,measured);
        SelfTest.check(ResultsPanel.resultFiles(fallback).size()==1,"Migrated Results fallback failed");
        Files.writeString(local,measured);
        SelfTest.check(ResultsPanel.resultFiles(fallback).size()==1&&ResultsPanel.resultFiles(fallback).get("run").equals(local),"Results duplicates or local priority failed");
        @SuppressWarnings("unchecked")Map<String,Object> overloaded=(Map<String,Object>)Json.parse(Files.readString(root.resolve("tests/fixtures/measured-overloaded-one-hour-summary.json")));
        SelfTest.check(ResultsPanel.assessment(overloaded).startsWith("不满足"),"Overloaded run presented as stable");
        AudioDsp dsp=new AudioDsp();float[] signal=new float[1664],out=new float[1664];Arrays.fill(signal,10);
        int limited=dsp.render(signal,out,.25,true);SelfTest.check(limited>0,"Limiter not activated");
        for(int i=0;i<out.length;i+=2){SelfTest.check(Math.abs(out[i])<=.150001,"Peak limit");SelfTest.check(out[i]==out[i+1],"Equal channel gain");}
        dsp.render(signal,out,.25,false);for(float v:out)SelfTest.check(v==0,"Disabled audio");
        Arrays.fill(signal,1);for(int i=0;i<8;i++)dsp.render(signal,out,.02,true);
        SelfTest.check(Math.abs(out[out.length-1]-.02)<.001,"Volume decrease did not reach requested low gain");
        try{dsp.render(signal,out,Double.NaN,true);throw new AssertionError("NaN gain accepted");}catch(IllegalArgumentException expected){}
        Object json=Json.parse("{\"path\":\"C:\\\\日本\\nfile\",\"x\":[1,true,null,-2.5]}");SelfTest.check(Json.parse(Json.stringify(json)) instanceof Map,"JSON roundtrip");
        try{Json.parse("{\"x\":1}oops");throw new AssertionError("Trailing JSON accepted");}catch(IllegalArgumentException expected){}
        for(int frames:new int[]{416,832,1664})try(Backend backend=new Backend(root,2,frames)){
            Backend.Result result=backend.process(new float[(frames+64)*2]);SelfTest.check(result.audio().length==frames*2,"Frame protocol");for(float v:result.audio())SelfTest.check(v==0,"Zero response");
            long pid=backend.pid();backend.close();waitDead(pid);SelfTest.check(!ProcessHandle.of(pid).map(ProcessHandle::isAlive).orElse(false),"Child alive");
        }
        float[] probe=new float[896*2];Random rng=new Random(78);for(int i=0;i<probe.length;i++)probe[i]=(rng.nextFloat()-.5f)*.03f;
        try(Backend bank=new Backend(root,2,832,()->false,"siren,car_horn",true)){
            Backend.Result mixed=bank.process(probe);SelfTest.check(mixed.siren()!=null&&mixed.horn()!=null,"Independent stems missing");
            for(int i=0;i<mixed.audio().length;i++)SelfTest.check(Math.abs(mixed.audio()[i]-mixed.siren()[i]-mixed.horn()[i])<1e-6,"Stem sum mismatch");
            bank.setTargets("siren");float[] first=bank.process(probe).audio().clone();bank.setTargets("car_horn");SelfTest.check(bank.process(probe).siren()==null,"Deselected stem remained visible");
            bank.setTargets("siren");SelfTest.check(Arrays.equals(first,bank.process(probe).audio()),"Target switch failed to reset state");
        }
        try{Backend.mask("bicycle_bell");throw new AssertionError("Bell accepted as extraction class");}catch(IllegalArgumentException expected){}
        AtomicBoolean cancel=new AtomicBoolean();AtomicReference<Throwable> failure=new AtomicReference<>();
        Thread loading=new Thread(()->{try(Backend ignored=new Backend(root,2,832,cancel::get)){failure.set(new AssertionError("Cancelled load succeeded"));}catch(Exception expected){}});
        loading.start();Thread.sleep(40);cancel.set(true);loading.join(4000);SelfTest.check(!loading.isAlive(),"Cancelled startup hung");SelfTest.check(failure.get()==null,"Cancel failure");
        testEngine(root,null,"missing device");testEngine(root,root.resolve("tests/does-not-exist.wav"),"missing file");
        CountDownLatch stopped=new CountDownLatch(1);AudioEngine engine=new AudioEngine(root,new AudioEngine.Listener(){public void update(float[] a,float[] b,AudioEngine.Metrics m){}public void status(String s){}public void finished(String s){stopped.countDown();}});
        engine.start(null,null,null,2);engine.close();SelfTest.check(stopped.await(5,TimeUnit.SECONDS),"Stop during load hung");SelfTest.check(engine.awaitStopped(1000),"Engine thread leaked");
        CountDownLatch cancelledTask=new CountDownLatch(1);AtomicInteger code=new AtomicInteger();
        try(ProcessTask task=new ProcessTask()){
            task.run(java.util.List.of(root.resolve(".venv/Scripts/python.exe").toString(),"-c","import time;time.sleep(30)"),root,s->{},(exit,text)->{code.set(exit);cancelledTask.countDown();});
            Thread.sleep(80);task.cancel();SelfTest.check(cancelledTask.await(5,TimeUnit.SECONDS),"Task cancel hung");SelfTest.check(code.get()==-2,"Cancelled task not reported as cancelled");
        }
        CountDownLatch timeoutDone=new CountDownLatch(1);AtomicInteger timeoutCode=new AtomicInteger();
        try(ProcessTask task=new ProcessTask()){
            task.run(java.util.List.of(root.resolve(".venv/Scripts/python.exe").toString(),"-c","import time;time.sleep(10)"),root,s->{},(exit,text)->{timeoutCode.set(exit);timeoutDone.countDown();},200);
            SelfTest.check(timeoutDone.await(5,TimeUnit.SECONDS)&&timeoutCode.get()==-3,"Bounded file task timeout failed");
        }
        System.out.println("Lifecycle / DSP / JSON / IPC formats / startup cancel / unavailable-device error PASS (no physical devices opened)");
    }
    private static void testEngine(Path root,Path file,String name)throws Exception{
        CountDownLatch done=new CountDownLatch(1);AtomicReference<String> message=new AtomicReference<>();
        AudioEngine engine=new AudioEngine(root,new AudioEngine.Listener(){public void update(float[] a,float[] b,AudioEngine.Metrics m){throw new AssertionError("Unexpected audio");}public void status(String s){}public void finished(String s){message.set(s);done.countDown();}});
        engine.start(null,null,file,2);SelfTest.check(done.await(10,TimeUnit.SECONDS),name+" timeout");SelfTest.check(message.get().startsWith("错误"),name+" error missing");SelfTest.check(engine.awaitStopped(1000),name+" leaked thread");
    }
    private static void waitDead(long pid)throws InterruptedException{long end=System.nanoTime()+2_000_000_000L;while(ProcessHandle.of(pid).map(ProcessHandle::isAlive).orElse(false)&&System.nanoTime()<end)Thread.sleep(20);}
}
