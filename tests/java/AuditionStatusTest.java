package lab;
import javax.swing.*;
import java.awt.event.*;
import java.nio.file.*;
import java.lang.reflect.*;
import java.util.*;
import java.util.List;

/** Actual Swing actions and muted PCM transport; no inference or physical devices. */
public final class AuditionStatusTest {
    static Object field(Object o,String name)throws Exception{Field f=o.getClass().getDeclaredField(name);f.setAccessible(true);return f.get(o);}
    static void call(Object o,String name)throws Exception{Method m=o.getClass().getDeclaredMethod(name);m.setAccessible(true);m.invoke(o);}
    static void require(boolean ok,String why){if(!ok)throw new AssertionError(why);}
    public static void main(String[] args)throws Exception{
        System.setProperty("lab.testMode","true");System.setProperty("lab.startMuted","true");System.setProperty("lab.warningSettingsTest","audition-"+UUID.randomUUID());Path root=Path.of(args[0]),saved=Path.of(args[1]),output=Path.of(args[2]);Ui.initialize(root);var bundle=HearingRun.read(saved);List<String> checks=new ArrayList<>();
        SwingUtilities.invokeAndWait(()->{DetectionWindow w=null;try{
            w=new DetectionWindow(root);w.addNotify();((javax.swing.Timer)field(w,"timer")).stop();Method load=w.getClass().getDeclaredMethod("loadHearing",HearingRun.Bundle.class);load.setAccessible(true);load.invoke(w,bundle);JLabel label=(JLabel)field(w,"simulationStatus");
            for(String trackName:List.of("resultTrack","environmentTrack","musicTrack")){
                AudioTrackPanel track=(AudioTrackPanel)field(w,trackName);if(!trackName.equals("resultTrack"))track.load(bundle.files().get(0),bundle.files().get(0));track.markPrevious();((JButton)field(track,"play")).doClick();call(w,"renderSimulation");require(track.transport.playing(),"Play action did not run transport");require(label.getText().equals(String.format(Ui.t("sim.audition.playing"),track.auditionLabel()))&&label.getText().contains(Ui.t("sim.previous")),"Playing status/previous flag lost: "+trackName);
                JSlider slider=(JSlider)field(track,"seek");slider.setValue(2500);call(w,"renderSimulation");require(track.transport.playing()&&label.getText().contains(Ui.t("sim.previous")),"Slider seek paused active audition");
                ((JButton)field(track,"pause")).doClick();call(w,"renderSimulation");require(!track.transport.playing()&&label.getText().equals(String.format(Ui.t("sim.audition.paused"),track.auditionLabel())),"Pause status lost");
                track.transport.seek(track.transport.frames());call(w,"renderSimulation");require(label.getText().equals(String.format(Ui.t("sim.audition.complete"),track.auditionLabel())),"EOF status lost");
                slider.setValue(1000);call(w,"renderSimulation");require(!track.transport.playing()&&label.getText().equals(String.format(Ui.t("sim.audition.paused"),track.auditionLabel())),"Paused slider seek autoplays or loses paused status");slider.setValue(10000);call(w,"renderSimulation");require(label.getText().equals(String.format(Ui.t("sim.audition.complete"),track.auditionLabel())),"Slider seek to EOF loses completion status");checks.add(trackName+": true playing/paused/EOF, prior-result flag, active seek preserves play and paused seek stays paused");
            }
            AudioTrackPanel result=(AudioTrackPanel)field(w,"resultTrack");((JButton)field(result,"play")).doClick();call(w,"renderSimulation");call(w,"stopDetection");call(w,"renderSimulation");require(label.getText().equals(Ui.t("sim.stopped"))&&!result.transport.playing(),"Explicit stop overwritten by paused text");checks.add("explicit stop remains stopped and clears audition tracking");
            String before=label.getText();result.transport.load(bundle.files().get(0));call(w,"renderSimulation");require(label.getText().equals(before)&&!result.transport.playing(),"Load changed state or autoplays");checks.add("loading files never starts playback");
            for(String language:List.of("zh","ja","en")){Ui.language=language;for(String key:List.of("sim.audition.playing","sim.audition.paused","sim.audition.complete"))require(String.format(Ui.t(key),"track").contains("track"),"Missing localized status");}require(Ui.missing.isEmpty(),"Missing translation");checks.add("all new statuses available in Chinese/Japanese/English");require(!((WarningAudio)field(w,"audio")).armed(),"Test lost voluntary mute");
        }catch(Exception e){throw new RuntimeException(e);}finally{if(w!=null)w.dispatchEvent(new WindowEvent(w,WindowEvent.WINDOW_CLOSING));}});
        Files.createDirectories(output.getParent());Files.writeString(output,Json.pretty(Map.of("passed",true,"checks",checks,"java_runtime",System.getProperty("java.runtime.version"),"new_inference_calls",0,"physical_audio_opened",false,"actual_visible_CUA",false)));System.out.println("PASS "+checks.size()+" audition status/seek groups");
    }
}
