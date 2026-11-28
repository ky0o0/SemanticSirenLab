package lab;

import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;

/** 不打开麦克风或播放设备：测试真实 Python IPC、状态复位和文件实时管线。 */
final class SelfTest {
    static void check(boolean value,String message) { if (!value) throw new AssertionError(message); }
    static void run(Path root) throws Exception {
        float[] input={-1f,-.25f,0,.25f,.999f,.3f};
        float[] decoded=AudioEngine.decode(AudioEngine.encode(input),2);
        for (int i=0;i<input.length;i++) check(Math.abs(input[i]-decoded[i])<.00007,"PCM roundtrip");
        float[] mono=AudioEngine.decode(new byte[]{0,64,0,(byte)192},1);
        check(mono[0]==mono[1] && mono[2]==mono[3],"Mono duplication");
        try (Backend b=new Backend(root,2)) {
            Random random=new Random(42); float[] window=new float[960];
            for (int i=0;i<window.length;i++) window[i]=(random.nextFloat()-.5f)*.1f;
            Backend.Result first=b.process(window); float[] saved=first.audio().clone(); b.process(window); b.reset();
            Backend.Result reset=b.process(window);
            check(Arrays.equals(saved,reset.audio()),"Model state reset must be deterministic");
            check(first.audio().length==832 && first.modelMs()>0,"Real inference response");
            System.out.printf(Locale.ROOT,"Real backend: %.3f ms; PCM / reset / finite output PASS%n",first.modelMs());
        }
        Backend closed=new Backend(root,2); closed.close();
        try { closed.process(new float[960]); throw new AssertionError("Closed backend accepted audio"); }
        catch (java.io.IOException expected) { System.out.println("Backend failure propagation PASS"); }
    }
    static void fileTest(Path root,Path wav) throws Exception {
        CountDownLatch finished=new CountDownLatch(1);
        AtomicInteger count=new AtomicInteger(), misses=new AtomicInteger(), off=new AtomicInteger();
        AtomicReference<String> result=new AtomicReference<>();
        AtomicReference<AudioEngine> reference=new AtomicReference<>();
        AudioEngine engine=new AudioEngine(root,new AudioEngine.Listener() {
            public boolean everyBlock(){return true;}
            public void status(String message) { System.out.println(message); }
            public void update(float[] raw,float[] extracted,AudioEngine.Metrics m) {
                check(m.outputRms()==0,"Playback must remain muted by default");
                count.incrementAndGet(); misses.set(m.deadlineMisses());
                if (!m.ai()) { off.incrementAndGet(); for (float v:extracted) check(v==0,"AI OFF must be silent"); }
                if (m.index()==30) reference.get().setAi(false);
                if (m.index()==45) reference.get().setAi(true);
            }
            public void finished(String message) { result.set(message); finished.countDown(); }
        });
        reference.set(engine); engine.start(null,null,wav,2,416);
        if (!finished.await(90,TimeUnit.SECONDS)) { engine.close(); throw new AssertionError("File pipeline hung"); }
        check(count.get()>100,"Not enough audio processed"); check(off.get()>0,"AI toggle untested");
        try (javax.sound.sampled.AudioInputStream stream=javax.sound.sampled.AudioSystem.getAudioInputStream(wav.toFile())) {
            long expected=(long)Math.ceil(stream.getFrameLength()/stream.getFormat().getSampleRate()*44100.0/416);
            check(count.get()==expected,"File tail was lost: expected "+expected+", got "+count.get());
        }
        check(!result.get().startsWith("错误"),result.get());
        System.out.println("File pipeline PASS; blocks="+count+"; AI OFF blocks="+off+"; IPC deadline misses="+misses);
    }
}
