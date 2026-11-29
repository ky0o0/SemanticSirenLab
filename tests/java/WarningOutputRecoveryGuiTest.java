package lab;
import javax.swing.*;
import java.awt.event.*;
import java.lang.reflect.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.atomic.*;
import java.util.concurrent.*;
import java.util.function.*;

/** Exercise the real Swing failure callback, with no model or output device. */
public final class WarningOutputRecoveryGuiTest {
    private static Object field(Object value,String name)throws Exception{Field f=value.getClass().getDeclaredField(name);f.setAccessible(true);return f.get(value);}
    private static void set(Object value,String name,Object next)throws Exception{Field f=value.getClass().getDeclaredField(name);f.setAccessible(true);f.set(value,next);}
    @SuppressWarnings("unchecked") public static void main(String[] args)throws Exception{
        System.setProperty("lab.testMode","true");System.setProperty("lab.startMuted","true");System.setProperty("lab.warningSettingsTest","output-recovery-"+UUID.randomUUID());Path root=Path.of(args[0]);DetectionWindow[] window={null};AtomicReference<Exception> error=new AtomicReference<>();List<String> checks=new ArrayList<>();CountDownLatch blocked=new CountDownLatch(1),release=new CountDownLatch(1);
        try{
            SwingUtilities.invokeAndWait(()->{try{Ui.initialize(root);window[0]=new DetectionWindow(root);WarningState state=(WarningState)field(window[0],"state");long time=DetectionWindow.now();state.observe(.9,0,time);state.observe(.9,0,time+1);
                if(!state.active())throw new AssertionError("Synthetic active state not established");checks.add("explicit synthetic active warning established; not model result");
                DetectionEngine engine=new DetectionEngine(root,new DetectionEngine.Listener(){public void score(WarningBackend.Score s,double sec){}public void status(String t){}public void finished(String t){}});
                ((AtomicBoolean)field(engine,"running")).set(true);set(window[0],"engine",engine);set(window[0],"externalEnabled",true);((JCheckBox)field(window[0],"external")).setSelected(true);((JCheckBox)field(window[0],"mute")).setSelected(false);((JButton)field(window[0],"stop")).setEnabled(true);
            }catch(Exception e){error.set(e);}});
            if(error.get()!=null)throw error.get();
            SwingUtilities.invokeLater(()->{blocked.countDown();try{release.await(5,TimeUnit.SECONDS);}catch(InterruptedException e){Thread.currentThread().interrupt();}});
            if(!blocked.await(3,TimeUnit.SECONDS))throw new AssertionError("EDT backlog was not established");
            WarningAudio injectedAudio=(WarningAudio)field(window[0],"audio");Thread inject=new Thread(()->((Consumer<String>)uncheckedField(injectedAudio,"failureListener")).accept("injected software output failure"),"software-output-fault");inject.start();inject.join(3000);
            if(inject.isAlive()||((DetectionEngine)field(window[0],"engine")).running()||((WarningState)field(window[0],"state")).active()||(Boolean)field(window[0],"externalEnabled"))throw new AssertionError("Safety shutdown waited for blocked EDT");checks.add("blocked EDT does not delay detector shutdown, state end or external restore request");release.countDown();
            SwingUtilities.invokeAndWait(()->{try{if(error.get()!=null)throw error.get();WarningState state=(WarningState)field(window[0],"state");WarningAudio audio=(WarningAudio)field(window[0],"audio");DetectionEngine engine=(DetectionEngine)field(window[0],"engine");
                if(engine.running()||state.active())throw new AssertionError("Failure did not stop detector/reset warning");checks.add("real EDT callback stopped engine and ended active warning");
                if(audio.armed()||audio.musicPlaying()||(Boolean)field(window[0],"externalEnabled")||!((JCheckBox)field(window[0],"mute")).isSelected()||((JCheckBox)field(window[0],"external")).isSelected())throw new AssertionError("Failure left output armed");checks.add("music/output and external duck checkbox all disabled");
                String translated=Ui.t("d.output.failed");if(translated.equals("d.output.failed")||Ui.missing.contains("d.output.failed")||((JButton)field(window[0],"stop")).isEnabled()||!((JLabel)field(window[0],"status")).getText().equals(translated))throw new AssertionError("Terminal UI status or translation missing");checks.add("terminal controls and translated error status updated");
                if(Math.abs(state.factor(DetectionWindow.now()+3000)-1)>1e-9)throw new AssertionError("Restore target is not1");checks.add("internal state restore target1; external restore requested, physical session effect not measured");
            }catch(Exception e){error.set(e);}});
            if(error.get()!=null)throw error.get();
        }finally{release.countDown();SwingUtilities.invokeAndWait(()->{if(window[0]!=null)window[0].dispatchEvent(new WindowEvent(window[0],WindowEvent.WINDOW_CLOSING));});}
        Files.writeString(Path.of(args[1]),Json.pretty(Map.of("passed",true,"checks",checks,"java_runtime",System.getProperty("java.runtime.version"),"model_loaded",false,"microphone_opened",false,"physical_output_opened",false,"actual_visible_CUA",false,"scope","Real Swing callback with synthetic active state and idle Engine fault injection; no hardware unplug/listening claim")));System.out.println("PASS "+checks.size()+" offscreen Swing recovery checks; no audio/model");
    }
    private static Object uncheckedField(Object value,String name){try{return field(value,name);}catch(Exception e){throw new RuntimeException(e);}}
}
