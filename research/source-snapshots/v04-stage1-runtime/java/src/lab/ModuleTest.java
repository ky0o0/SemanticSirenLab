package lab;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
/** Extraction regressions use generated arrays and licensed files, never audio lines. */
final class ModuleTest {
    static void run(Path root)throws Exception{
        SelfTest.check(!Ui.publicText(root.toString()+"/file.wav").contains(root.toString()),"Project path exposed in display text");
        float[] context=new float[32768];for(int i=0;i<context.length/2;i++)context[i*2]=context[i*2+1]=(float)(.02*Math.sin(2*Math.PI*440*i/44100));
        AtomicReference<Throwable> failure=new AtomicReference<>();CountDownLatch done=new CountDownLatch(1);AtomicReference<AudioEngine> engineRef=new AtomicReference<>();AtomicInteger blocks=new AtomicInteger(),stems=new AtomicInteger();AtomicReference<String> finish=new AtomicReference<>();
        AudioEngine.Listener listener=new AudioEngine.Listener(){
            public boolean everyBlock(){return true;}public boolean wantsStems(){return true;}
            public void status(String s){}public void finished(String s){finish.set(s);done.countDown();}
            public void update(float[] raw,float[] audio,AudioEngine.Metrics m){}
            public void snapshot(float[] raw,float[] audio,float[] siren,float[] horn,AudioEngine.Metrics m){try{
                SelfTest.check(m.outputRms()==0&&m.outputQueueMs()==0,"Physical output was enabled");for(float v:audio)SelfTest.check(Float.isFinite(v),"Invalid extracted sample");if(siren!=null&&horn!=null)stems.incrementAndGet();int index=blocks.incrementAndGet();AudioEngine engine=engineRef.get();
                if(index==5)engine.setTargetSounds("siren,car_horn",false);if(index==10)engine.setTargetSounds("car_horn",false);if(index==12)engine.setTargetSounds("siren",true);if(index==20){engine.setAi(false);}if(index==25)engine.setAi(true);
            }catch(Throwable e){failure.compareAndSet(null,e);engineRef.get().close();}}
        };
        AudioEngine engine=new AudioEngine(root,listener);engineRef.set(engine);engine.setTargetSounds("siren,car_horn",true);engine.start(null,null,root.resolve("samples/esc50-siren.wav"),1,1664);
        SelfTest.check(done.await(45,TimeUnit.SECONDS),"Multi-module engine did not finish");engine.close();SelfTest.check(engine.awaitStopped(3000),"Multi-module engine thread leaked");SelfTest.check(failure.get()==null,"Module callback: "+failure.get());SelfTest.check(!finish.get().startsWith("错误"),finish.get());SelfTest.check(blocks.get()>100&&stems.get()>0,"Recorded file / independent stems not exercised");
        double[] psd=SpectralPanel.periodogram(context);int peak=0;for(int i=1;i<psd.length;i++)if(psd[i]>psd[peak])peak=i;double hz=peak*22050.0/(psd.length-1);SelfTest.check(Math.abs(hz-440)<2,"Actual-sample FFT frequency");
        for(String invalid:new String[]{"NaN","Infinity","01","+1","1e999"})try{Json.parse(invalid);throw new AssertionError("Invalid JSON accepted");}catch(IllegalArgumentException expected){}
        String controls="\b\f\n\t\r\u0000日本";SelfTest.check(controls.equals(Json.parse(Json.pretty(Map.of("control",controls)))instanceof Map<?,?> m?m.get("control"):null),"JSON controls / pretty roundtrip");
        System.out.println("Siren/Horn joint/independent hot switches / muted EOF / FFT / strict JSON PASS");
    }
    private static void waitFor(java.util.function.BooleanSupplier condition,long ms,String why)throws Exception{long end=System.nanoTime()+ms*1_000_000;while(!condition.getAsBoolean()&&System.nanoTime()<end)Thread.sleep(10);SelfTest.check(condition.getAsBoolean(),why);}
}
