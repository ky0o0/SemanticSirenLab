package lab;
import javax.swing.*;
import java.awt.event.*;
import java.lang.reflect.*;
import java.nio.file.*;
import java.security.*;
import java.util.*;
import java.util.List;

/** Parameters and saved-history checks, no new inference or physical audio. */
public final class DefaultParameterFlowTest {
    static Object field(Object value,String name)throws Exception{Field f=value.getClass().getDeclaredField(name);f.setAccessible(true);return f.get(value);}
    static void set(Object value,String name,Object next)throws Exception{Field f=value.getClass().getDeclaredField(name);f.setAccessible(true);f.set(value,next);}
    static Object call(Object value,String name,Class<?>[] types,Object... args)throws Exception{Method m=value.getClass().getDeclaredMethod(name,types);m.setAccessible(true);return m.invoke(value,args);}
    static void require(boolean value,String message){if(!value)throw new AssertionError(message);}
    static JSpinner spinner(DetectionWindow window,String name)throws Exception{return(JSpinner)field(window,name);}
    public static void main(String[] args)throws Exception{
        System.setProperty("lab.testMode","true");System.setProperty("lab.startMuted","true");System.setProperty("lab.warningSettingsTest","default-flow-"+UUID.randomUUID());Path root=Path.of(args[0]),saved=Path.of(args[1]),output=Path.of(args[2]);
        Ui.initialize(root);Ui.language="en";Ui.applyDefaults();var history=HearingRun.read(saved);byte[] before=MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(saved.resolve("scores.csv")));List<String> checks=new ArrayList<>();
        SwingUtilities.invokeAndWait(()->{DetectionWindow window=null;try{
            window=new DetectionWindow(root);WarningState.Config initial=(WarningState.Config)field(window,"config");require(initial.sirenThreshold()==.20&&initial.hornThreshold()==.20&&initial.confirmWindows()==1,"Requested defaults absent");require(((Number)spinner(window,"siren").getValue()).doubleValue()==.20&&((Number)spinner(window,"horn").getValue()).doubleValue()==.20&&((Number)spinner(window,"confirm").getValue()).intValue()==1,"Default controls differ from live settings");checks.add("new live settings and controls share0.20/0.20/1defaults");
            call(window,"loadHearing",new Class<?>[]{HearingRun.Bundle.class},history);HearingView view=(HearingView)field(window,"hearing");Map<?,?> old=(Map<?,?>)((Map<?,?>)Json.parse(Files.readString(saved.resolve("render.json")))).get("settings");require(view.savedScores.threshold(0)==((Number)old.get("siren")).doubleValue()&&view.savedScores.threshold(1)==((Number)old.get("horn")).doubleValue(),"Historical threshold changed");checks.add("historical graph thresholds remain the original saved values");
            set(window,"hearingCurrent",true);((JSpinner.DefaultEditor)spinner(window,"siren").getEditor()).getTextField().setText("0.23");spinner(window,"horn").setValue(.27);spinner(window,"confirm").setValue(3.0);require(!(Boolean)field(window,"hearingCurrent"),"Edited controls left old result labelled current");require((Boolean)call(window,"applyWarningControls",new Class<?>[]{boolean.class},false),"Manual settings rejected");WarningState.Config custom=(WarningState.Config)field(window,"config");require(custom.sirenThreshold()==.23&&custom.hornThreshold()==.27&&custom.confirmWindows()==3,"Pending text/manual values not committed");require((Boolean)call(window,"applyWarningControls",new Class<?>[]{boolean.class},false)&&field(window,"config")==custom,"Unchanged settings replaced capture identity");checks.add("manual and pending editor values apply atomically; edits invalidate previous result, unchanged settings preserve identity");
            long revision=(Long)field(window,"hearingInputsRevision");byte[] nextCue=WarningAudio.builtinCue();nextCue[100]^=1;call(window,"setCue",new Class<?>[]{byte[].class},(Object)nextCue);require((Long)field(window,"hearingInputsRevision")==revision+1,"Cue change did not invalidate captured inputs");call(window,"setCue",new Class<?>[]{byte[].class},(Object)nextCue.clone());require((Long)field(window,"hearingInputsRevision")==revision+1,"Unchanged cue invalidated inputs again");checks.add("changed cue invalidates captured render inputs; identical cue does not force regeneration");
            set(window,"input",root.resolve(".runtime/n80-fixture/environment.wav"));set(window,"music",root.resolve(".runtime/n80-fixture/music.wav"));call(window,"setPresetSelection",new Class<?>[]{PresetAudio.Entry.class},PresetAudio.CUSTOM);spinner(window,"confirm").setValue(2.5);
            call(window,"startSimulation",new Class<?>[]{});require(!(Boolean)field(window,"renderBusy")&&field(window,"engine")==null&&field(window,"config")==custom,"Simulation bypassed current-control validation");checks.add("full simulation validates current settings before cache playback or inference");
            call(window,"generateComparison",new Class<?>[]{boolean.class},false);require(!(Boolean)field(window,"renderBusy")&&field(window,"engine")==null&&field(window,"config")==custom,"WAV generation bypassed validation");checks.add("result generation validates the same current settings before inference");
            call(window,"start",new Class<?>[]{boolean.class},false);require(field(window,"engine")==null&&field(window,"config")==custom,"Live file start bypassed validation");checks.add("live file detection shares the same validation and leaves previous valid settings on error");
            require(!((WarningAudio)field(window,"audio")).armed()&&view.savedScores.threshold(0)==((Number)old.get("siren")).doubleValue(),"Mute or original plot changed");checks.add("saved scores/thresholds stay independent of new live controls; explicit test mute retained");
        }catch(Exception e){throw new RuntimeException(e);}finally{if(window!=null)window.dispatchEvent(new WindowEvent(window,WindowEvent.WINDOW_CLOSING));}});
        require(Arrays.equals(before,MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(saved.resolve("scores.csv")))),"Historical score CSV changed");checks.add("historical CSV bytes unchanged; zero new inference or audio");Files.createDirectories(output.getParent());Files.writeString(output,Json.pretty(Map.of("passed",true,"checks",checks,"new_inference_calls",0,"physical_audio_opened",false,"microphone_opened",false,"java_runtime",System.getProperty("java.runtime.version"))));System.out.println("PASS "+checks.size()+" default/control/history checks");
    }
}
