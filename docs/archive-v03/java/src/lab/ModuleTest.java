package lab;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
/** Optional-module regressions use generated arrays and licensed files, never audio lines. */
final class ModuleTest {
    static void run(Path root)throws Exception{
        if(!Files.isRegularFile(root.resolve(".venv-yamnet/Scripts/python.exe"))){System.out.println("SKIP optional module: run AuxSetup.cmd");return;}
        float[] context=new float[BellBackend.WINDOW*2];for(int i=0;i<context.length/2;i++)context[i*2]=context[i*2+1]=(float)(.02*Math.sin(2*Math.PI*440*i/44100));
        try(BellBackend bell=new BellBackend(root,()->false)){
            bell.offer(context,0,BellBackend.WINDOW,0);waitFor(()->bell.latest()!=null,5000,"No real classifier response");SelfTest.check(bell.latest().inputEndFrame()==BellBackend.WINDOW,"Classifier timeline");SelfTest.check(bell.offered()==1&&bell.completed()==1,"Classifier counters");
            SelfTest.check(bell.latest().resampleScale()==1,"Valid amplitude was altered");
            bell.enabled(false);bell.enabled(true);float[] fullScale=new float[BellBackend.WINDOW*2];for(int i=0;i<fullScale.length/2;i++)fullScale[2*i]=fullScale[2*i+1]=(float)Math.signum(Math.sin(i*.021));
            bell.offer(fullScale,0,BellBackend.WINDOW,0);waitFor(()->bell.latest()!=null,5000,"Full-scale resampling guard failed");SelfTest.check(bell.latest().resampleScale()<1&&bell.latest().resampleScale()>0,"Resampling gain not recorded");
            bell.enabled(false);SelfTest.check(bell.latest()==null,"Paused score not cleared");bell.enabled(true);bell.offer(context,0,416,0);Thread.sleep(40);SelfTest.check(bell.latest()==null,"Classifier reused pre-pause context");
            ProcessHandle handle=ProcessHandle.of(bell.pid()).orElseThrow();var children=handle.descendants().toList();for(var child:children)child.destroyForcibly();handle.destroyForcibly();bell.offer(context,0,BellBackend.WINDOW,416);waitFor(()->bell.error()!=null,6000,"Killed classifier not reported");
            for(var child:children)waitFor(()->!child.isAlive(),3000,"Classifier child leaked");
        }
        try(BellBackend restarted=new BellBackend(root,()->false)){restarted.offer(context,0,BellBackend.WINDOW,0);waitFor(()->restarted.latest()!=null,5000,"Explicit classifier restart failed");}
        AtomicBoolean cancelled=new AtomicBoolean();Thread startup=new Thread(()->{try(BellBackend ignored=new BellBackend(root,cancelled::get)){throw new AssertionError("Cancelled classifier startup succeeded");}catch(Exception expected){}});startup.start();Thread.sleep(50);cancelled.set(true);startup.join(5000);SelfTest.check(!startup.isAlive(),"Classifier startup cancel leaked");
        AtomicReference<Throwable> failure=new AtomicReference<>();CountDownLatch done=new CountDownLatch(1);AtomicReference<AudioEngine> engineRef=new AtomicReference<>();AtomicInteger blocks=new AtomicInteger(),stems=new AtomicInteger();AtomicReference<String> finish=new AtomicReference<>();
        AudioEngine.Listener listener=new AudioEngine.Listener(){
            public boolean everyBlock(){return true;}public boolean wantsStems(){return true;}
            public void status(String s){}public void finished(String s){finish.set(s);done.countDown();}
            public void update(float[] raw,float[] audio,AudioEngine.Metrics m){}
            public void snapshot(float[] raw,float[] audio,float[] siren,float[] horn,AudioEngine.Metrics m){try{
                SelfTest.check(m.outputRms()==0&&m.outputQueueMs()==0,"Physical output was enabled");for(float v:audio)SelfTest.check(Float.isFinite(v),"Invalid extracted sample");if(siren!=null&&horn!=null)stems.incrementAndGet();int index=blocks.incrementAndGet();AudioEngine engine=engineRef.get();
                if(index==5)engine.setTargetSounds("siren,car_horn",true,false);if(index==10)engine.setTargetSounds("",true,false);if(index==12)engine.setTargetSounds("siren",true,true);if(index==20){engine.setAi(false);SelfTest.check(engine.bellScore()==null,"AI OFF kept stale score");}if(index==25)engine.setAi(true);
            }catch(Throwable e){failure.compareAndSet(null,e);engineRef.get().close();}}
        };
        AudioEngine engine=new AudioEngine(root,listener);engineRef.set(engine);engine.setTargetSounds("siren,car_horn",true,true);engine.start(null,null,root.resolve("samples/esc50-siren.wav"),1,1664);
        SelfTest.check(done.await(45,TimeUnit.SECONDS),"Multi-module engine did not finish");engine.close();SelfTest.check(engine.awaitStopped(3000),"Multi-module engine thread leaked");SelfTest.check(failure.get()==null,"Module callback: "+failure.get());SelfTest.check(!finish.get().startsWith("错误"),finish.get());SelfTest.check(blocks.get()>100&&stems.get()>0,"Recorded file / independent stems not exercised");
        double[] psd=SpectralPanel.periodogram(context);int peak=0;for(int i=1;i<psd.length;i++)if(psd[i]>psd[peak])peak=i;double hz=peak*22050.0/(psd.length-1);SelfTest.check(Math.abs(hz-440)<2,"Actual-sample FFT frequency");
        for(String invalid:new String[]{"NaN","Infinity","01","+1","1e999"})try{Json.parse(invalid);throw new AssertionError("Invalid JSON accepted");}catch(IllegalArgumentException expected){}
        String controls="\b\f\n\t\r\u0000日本";SelfTest.check(controls.equals(Json.parse(Json.pretty(Map.of("control",controls)))instanceof Map<?,?> m?m.get("control"):null),"JSON controls / pretty roundtrip");
        System.out.println("Optional real YAMNet / context reset / process failure / restart / startup cancel / multi-module hot switches / muted EOF / FFT / strict JSON PASS");
    }
    private static void waitFor(java.util.function.BooleanSupplier condition,long ms,String why)throws Exception{long end=System.nanoTime()+ms*1_000_000;while(!condition.getAsBoolean()&&System.nanoTime()<end)Thread.sleep(10);SelfTest.check(condition.getAsBoolean(),why);}
}
