package lab;
import javax.sound.sampled.*;
import java.io.*;
import java.lang.reflect.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.atomic.*;
/** Resource release must continue after an unplugged input's stop/close fails. */
public final class DetectionCleanupFaultTest {
    private static void set(Object value,String name,Object next)throws Exception{Field f=value.getClass().getDeclaredField(name);f.setAccessible(true);f.set(value,next);}
    public static void main(String[] args)throws Exception{
        System.setProperty("lab.testMode","true");AtomicInteger stops=new AtomicInteger(),closes=new AtomicInteger(),streamCloses=new AtomicInteger();
        TargetDataLine mic=(TargetDataLine)Proxy.newProxyInstance(DetectionCleanupFaultTest.class.getClassLoader(),new Class<?>[]{TargetDataLine.class},(proxy,method,values)->{
            if(method.getName().equals("stop")){stops.incrementAndGet();throw new IllegalStateException("injected disconnected capture stop");}
            if(method.getName().equals("close")){closes.incrementAndGet();throw new IllegalStateException("injected disconnected capture close");}
            throw new AssertionError("No physical capture is allowed: "+method.getName());
        });
        AudioInputStream stream=new AudioInputStream(new ByteArrayInputStream(new byte[0]){@Override public void close()throws IOException{streamCloses.incrementAndGet();throw new IOException("injected stream close");}},AudioEngine.STEREO,0);
        DetectionEngine engine=new DetectionEngine(Path.of(args[0]),new DetectionEngine.Listener(){public void score(WarningBackend.Score s,double t){}public void status(String s){}public void finished(String s){}});
        set(engine,"capture",mic);set(engine,"stream",stream);engine.close();
        if(engine.running()||stops.get()!=1||closes.get()!=1||streamCloses.get()!=1)throw new AssertionError("First release error prevented subsequent release");
        if(!engine.cleanupWarning().contains("microphone stop")||!engine.cleanupWarning().contains("microphone close")||!engine.cleanupWarning().contains("input close"))throw new AssertionError("Cleanup failures were hidden");
        engine.close();if(stops.get()!=1||closes.get()!=1||streamCloses.get()!=1)throw new AssertionError("Release retried stale resource references");
        Files.writeString(Path.of(args[1]),Json.pretty(Map.of("passed",true,"checks",List.of("capture stop failure still attempts capture close and input stream close","all three cleanup errors retained for terminal status","repeat close does not retry stale references"),"java_runtime",System.getProperty("java.runtime.version"),"physical_microphone_opened",false,"physical_output_opened",false,"model_loaded",false)));System.out.println("PASS 3 input cleanup fault checks; no physical devices");
    }
}
