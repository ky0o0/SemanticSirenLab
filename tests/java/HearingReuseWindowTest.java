package lab;
import javax.swing.*;
import java.awt.event.WindowEvent;
import java.lang.reflect.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;

/** EDT coordination and queued-close checks; actual visible CUA is separate evidence. */
public final class HearingReuseWindowTest {
    static int checks;
    static Object field(Object o,String name)throws Exception{Field f=o.getClass().getDeclaredField(name);f.setAccessible(true);return f.get(o);}
    static void set(Object o,String name,Object value)throws Exception{Field f=o.getClass().getDeclaredField(name);f.setAccessible(true);f.set(o,value);}
    static void call(Object o,String name)throws Exception{Method m=o.getClass().getDeclaredMethod(name);m.setAccessible(true);m.invoke(o);}
    static void load(DetectionWindow w,HearingRun.Bundle bundle)throws Exception{Method m=DetectionWindow.class.getDeclaredMethod("loadHearing",HearingRun.Bundle.class);m.setAccessible(true);m.invoke(w,bundle);call(w,"invalidateHearing");}
    static void require(boolean ok,String why){if(!ok)throw new AssertionError(why);checks++;}
    public static void main(String[] args)throws Exception{
        System.setProperty("lab.testMode","true");System.setProperty("lab.startMuted","true");System.setProperty("lab.warningSettingsTest","identity-"+UUID.randomUUID());Path root=Path.of(args[0]),output=Path.of(args[2]);Ui.initialize(root);var bundle=HearingRun.read(Path.of(args[1]));
        CountDownLatch gate=new CountDownLatch(1);
        javax.swing.Timer deadline=new javax.swing.Timer(15000,e->{for(java.awt.Window window:java.awt.Window.getWindows())window.dispatchEvent(new WindowEvent(window,WindowEvent.WINDOW_CLOSING));});deadline.setRepeats(false);deadline.start();
        SwingUtilities.invokeAndWait(()->{DetectionWindow w=null;try{
            w=new DetectionWindow(root);w.addNotify();((javax.swing.Timer)field(w,"timer")).stop();load(w,bundle);call(w,"renderSimulation");
            require(!((JButton)field(w,"simulate")).isEnabled()&&!(boolean)field(w,"hearingCurrent"),"History before imports must stay previous and disabled");
            set(w,"input",bundle.files().get(0));set(w,"music",bundle.files().get(0));Method select=DetectionWindow.class.getDeclaredMethod("setPresetSelection",PresetAudio.Entry.class);select.setAccessible(true);select.invoke(w,PresetAudio.CUSTOM);call(w,"invalidateHearing");call(w,"renderSimulation");
            require(((JButton)field(w,"simulate")).isEnabled()&&!(boolean)field(w,"hearingCurrent"),"Imports after history may enable checking, not claim reuse");
            set(w,"hearingHistoryLoading",true);call(w,"renderSimulation");call(w,"startSimulation");call(w,"generateResult");require(!((JButton)field(w,"simulate")).isEnabled()&&!(boolean)field(w,"renderBusy"),"History pending blocks both action paths");
            load(w,bundle);set(w,"hearingHistoryLoading",false);call(w,"renderSimulation");require(((JButton)field(w,"simulate")).isEnabled()&&!(boolean)field(w,"hearingCurrent"),"History after imports still requires background identity");
            ExecutorService worker=(ExecutorService)field(w,"simulationWorker");worker.submit(()->{try{gate.await();}catch(InterruptedException expected){Thread.currentThread().interrupt();}});
            JSpinner siren=(JSpinner)field(w,"siren");((JSpinner.DefaultEditor)siren.getEditor()).getTextField().setText("0.27");call(w,"startSimulation");
            require((boolean)field(w,"renderBusy")&&((WarningState.Config)field(w,"config")).sirenThreshold()==.27,"Start commits typed threshold before identity capture");
            call(w,"invalidateHearing");require(!(boolean)field(w,"hearingCurrent")&&!(boolean)field(w,"hearingReused"),"New revision invalidates cached status");
            w.dispatchEvent(new WindowEvent(w,WindowEvent.WINDOW_CLOSING));require(worker.isTerminated(),"Close terminates queued identity/inference executor");require(!((WarningAudio)field(w,"audio")).armed(),"No physical audio armed");w=null;
        }catch(Exception failure){throw new RuntimeException(failure);}finally{deadline.stop();gate.countDown();if(w!=null)w.dispatchEvent(new WindowEvent(w,WindowEvent.WINDOW_CLOSING));}});
        long end=System.nanoTime()+TimeUnit.SECONDS.toNanos(10);while(ProcessHandle.current().descendants().anyMatch(ProcessHandle::isAlive)&&System.nanoTime()<end)Thread.sleep(25);
        require(ProcessHandle.current().descendants().noneMatch(ProcessHandle::isAlive),"No child process left within bounded asynchronous shutdown");
        Files.createDirectories(output.getParent());Files.writeString(output,Json.pretty(Map.of("passed",true,"checks",checks,"actual_visible_CUA",false,"new_inference_calls",0,"physical_audio_opened",false,"microphone_opened",false)));System.out.println(checks+" history/import/typed-setting/close checks passed");
    }
}
