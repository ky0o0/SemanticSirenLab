package lab;
import javax.swing.*;
import java.awt.*;
import java.awt.event.*;
import java.lang.reflect.*;
import java.nio.file.*;
import java.util.*;
import java.util.List;
import java.util.concurrent.atomic.*;
/** Offscreen component/control regression; explicitly separate from actual CUA screenshots. */
public final class DetectionWorkspaceGuiTest {
    private static Object field(Object o,String name)throws Exception{Field f=o.getClass().getDeclaredField(name);f.setAccessible(true);return f.get(o);}
    private static JButton button(Component c,String text){if(c instanceof JButton b&&text.equals(b.getText()))return b;if(c instanceof Container p)for(Component child:p.getComponents()){JButton found=button(child,text);if(found!=null)return found;}return null;}
    private static void waitFor(java.util.concurrent.Callable<Boolean> condition)throws Exception{long until=System.nanoTime()+20_000_000_000L;while(System.nanoTime()<until){AtomicBoolean value=new AtomicBoolean();AtomicReference<Exception> error=new AtomicReference<>();SwingUtilities.invokeAndWait(()->{try{value.set(condition.call());}catch(Exception e){error.set(e);}});if(error.get()!=null)throw error.get();if(value.get())return;PacedClock.await(System.nanoTime()+20_000_000L);}throw new AssertionError("Bounded offscreen UI task timeout");}
    public static void main(String[] args)throws Exception{
        System.setProperty("lab.testMode","true");System.setProperty("lab.startMuted","true");System.setProperty("lab.warningSettingsTest","workspace-offscreen-"+UUID.randomUUID());Path root=Path.of(args[0]),source=root.resolve("samples/detection-v05/artificial-siren-then-silence.wav");List<String> checks=new ArrayList<>();DetectionWindow[] window={null};int index=0;
        try{for(String language:new String[]{"zh","ja","en"})for(boolean dark:new boolean[]{false,true}){
            SwingUtilities.invokeAndWait(()->{try{Ui.initialize(root);Ui.language=language;Ui.dark=dark;Ui.missing.clear();Ui.applyDefaults();window[0]=new DetectionWindow(root);JTabbedPane tabs=(JTabbedPane)field(window[0],"pages");if(tabs.getTabCount()!=4)throw new AssertionError("Expected four detector pages");if(!((JCheckBox)field(window[0],"mute")).isSelected()||!((JButton)field(window[0],"startMic")).isEnabled())throw new AssertionError("Explicit test mute was lost or manual microphone control unavailable");for(int i=0;i<4;i++){tabs.setSelectedIndex(i);window[0].getContentPane().doLayout();}if(!Ui.missing.isEmpty())throw new AssertionError("Missing translations: "+Ui.missing);}catch(Exception e){throw new RuntimeException(e);}});
            checks.add(language+"/"+dark+":4 tabs, translations, mic/output disabled");
            if(index++==0){
                SwingUtilities.invokeAndWait(()->window[0].importFile(source,false));waitFor(()->field(window[0],"input")!=null);Path imported=(Path)field(window[0],"input");
                waitFor(()->field(field(field(window[0],"fileView"),"spectrum"),"data")!=null);checks.add("actual file import and FFT worker completed offscreen; no AI or playback");
                DetectionRecordsPanel panel=(DetectionRecordsPanel)field(window[0],"replayPanel");waitFor(()->field(panel,"measured")!=null);
                SwingUtilities.invokeAndWait(()->{try{((JSpinner)field(panel,"siren")).setValue(.45);JButton run=button(panel,Ui.t("d.replay.run"));if(run==null)throw new AssertionError("Replay action absent");run.doClick();}catch(Exception e){throw new RuntimeException(e);}});
                waitFor(()->field(panel,"replay")!=null);WarningReplay.Result result=(WarningReplay.Result)field(panel,"replay");WarningState.Config live=(WarningState.Config)field(window[0],"config");if(result.config().sirenThreshold()!=.45||live.sirenThreshold()!=.35)throw new AssertionError("Replay failed or changed Live config");checks.add("actual saved scores replayed at0.45 without changing Live0.35");
                SwingUtilities.invokeAndWait(()->window[0].dispatchEvent(new WindowEvent(window[0],WindowEvent.WINDOW_CLOSING)));if(Files.exists(imported))throw new AssertionError("Closed offscreen window kept own private file copy");if(!Files.exists(source))throw new AssertionError("Original fixture removed");checks.add("offscreen close removed owned copy, original retained");window[0]=null;
            }else{SwingUtilities.invokeAndWait(()->window[0].dispatchEvent(new WindowEvent(window[0],WindowEvent.WINDOW_CLOSING)));window[0]=null;}
        }}finally{SwingUtilities.invokeAndWait(()->{if(window[0]!=null)window[0].dispatchEvent(new WindowEvent(window[0],WindowEvent.WINDOW_CLOSING));});}
        Files.writeString(Path.of(args[1]),Json.pretty(Map.of("passed",true,"checks",checks,"java_runtime",System.getProperty("java.runtime.version"),"offscreen_component_test",true,"actual_CUA_flow",false,"ai_model_loaded",false,"physical_audio_opened",false,"scope","New component/worker/control paths; actual visible four-page CUA still required")));System.out.println("PASS offscreen3 languages/2 themes, actual file FFT, replay, cache cleanup; no AI/audio");
    }
}
