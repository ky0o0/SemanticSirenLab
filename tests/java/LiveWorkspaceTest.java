package lab;
import javax.swing.*;
import java.awt.*;
import java.awt.event.*;
import java.lang.reflect.*;
import java.nio.file.*;
import java.util.*;
import java.util.List;
import java.util.concurrent.atomic.*;

/** Silent controller fixtures: no model, microphone, physical output or external volume writes. */
public final class LiveWorkspaceTest {
    static Object get(Object object,String name)throws Exception{Field f=object.getClass().getDeclaredField(name);f.setAccessible(true);return f.get(object);}
    static void set(Object object,String name,Object value)throws Exception{Field f=object.getClass().getDeclaredField(name);f.setAccessible(true);f.set(object,value);}
    static void call(Object object,String name)throws Exception{Method m=object.getClass().getDeclaredMethod(name);m.setAccessible(true);m.invoke(object);}
    static void require(boolean ok,String why){if(!ok)throw new AssertionError(why);}
    static boolean inside(Component child,Component parent){return SwingUtilities.isDescendingFrom(child,parent);}
    public static void main(String[] args)throws Exception{
        Path root=Path.of(args[0]),out=Path.of(args[1]);Files.createDirectories(out);Path isolated=out.resolve("isolated");Files.createDirectories(isolated.resolve("config"));Files.copy(root.resolve("config/locales.json"),isolated.resolve("config/locales.json"));
        System.setProperty("lab.testMode","true");System.setProperty("lab.startMuted","true");System.setProperty("lab.warningSettingsTest","live-"+UUID.randomUUID());
        List<String> checks=new ArrayList<>();AtomicReference<DetectionWindow> ref=new AtomicReference<>();AtomicReference<WarningState> stateRef=new AtomicReference<>();
        try{
            SwingUtilities.invokeAndWait(()->{try{
                Ui.initialize(isolated);DetectionWindow w=new DetectionWindow(isolated);ref.set(w);((javax.swing.Timer)get(w,"timer")).stop();JTabbedPane pages=(JTabbedPane)get(w,"pages");
                require(pages.getTabCount()==5&&pages.getSelectedIndex()==0,"Expected default Live and five pages");require(pages.getTitleAt(1).startsWith("Simulation"),"Old simulation was not separated");
                require(inside((Component)get(w,"startMic"),pages.getComponentAt(0)),"Microphone action not on Live");require(inside((Component)get(w,"outputs"),pages.getComponentAt(0)),"Headphone output not on Live");
                require(inside((Component)get(w,"liveChart"),pages.getComponentAt(0)),"Live score chart missing");require(inside((Component)get(w,"hearing"),pages.getComponentAt(1)),"Dual simulation chart lost");
                require(inside((Component)get(w,"simulate"),pages.getComponentAt(1)),"Simulation action lost");require(inside((Component)get(w,"fileView"),pages.getComponentAt(2)),"Test lost");checks.add("five pages / default Live / microphone and output on Live / simulation and Test preserved");
                WarningAudio audio=(WarningAudio)get(w,"audio");require(get(w,"engine")==null&&!audio.armed()&&audio.cueRequests()==0,"Startup performed detection or cue");checks.add("voluntary mute, no startup microphone / playback / cues");
                JCheckBox liveMute=(JCheckBox)get(w,"liveMute"),mute=(JCheckBox)get(w,"mute");liveMute.doClick();require(!mute.isSelected()&&audio.armed(),"Live unmute not shared");mute.doClick();require(liveMute.isSelected()&&!audio.armed(),"Simulation mute not shared");
                ((JSlider)get(w,"liveVolume")).setValue(13);require(((JSlider)get(w,"musicVolume")).getValue()==13,"Live volume diverges");((JSlider)get(w,"musicVolume")).setValue(10);require(((JSlider)get(w,"liveVolume")).getValue()==10,"Simulation volume diverges");checks.add("shared optional mute and low volume work from both pages without playback");
                Path music=DetectionWindow.createTestMusic(isolated);set(w,"music",music);((AudioTrackPanel)get(w,"musicTrack")).load(music,music);
                DetectionEngine fixture=new DetectionEngine(isolated,new DetectionEngine.Listener(){public void score(WarningBackend.Score score,double seconds){}public void status(String text){}public void finished(String text){}});((AtomicBoolean)get(fixture,"running")).set(true);set(fixture,"microphone",true);set(w,"engine",fixture);
                call(w,"startLiveMusic");require(fixture.running(),"Starting built-in music stopped detection");require((Boolean)get(w,"liveMusic"),"Live music mode not set");require(((AudioTrackPanel)get(w,"musicTrack")).transport.playing(),"Music transport not started");checks.add("manual music preserves an already-running microphone controller fixture");
                WarningState state=(WarningState)get(w,"state");state.configure(new WarningState.Config(.2,.2,1,.2,1,.5,.15),DetectionWindow.now());state.observe(0,.3,DetectionWindow.now());stateRef.set(state);
            }catch(Exception e){throw new RuntimeException(e);}});
            Thread.sleep(260);AudioTrackPanel music=(AudioTrackPanel)get(ref.get(),"musicTrack");require(Math.abs(music.transport.appliedFactor()-.5)<.001,"Warning did not reach live music gain path");checks.add("actual muted music transport applies warning factor0.5 outside simulation");
            stateRef.get().observe(0,0,DetectionWindow.now());Thread.sleep(230);stateRef.get().observe(0,0,DetectionWindow.now());Thread.sleep(210);require(Math.abs(music.transport.appliedFactor()-1)<.001,"Music did not restore");checks.add("warning release restores actual muted transport to1");
            SwingUtilities.invokeAndWait(()->{try{
                DetectionWindow w=ref.get();JTabbedPane pages=(JTabbedPane)get(w,"pages");for(String lang:List.of("zh","ja","en")){Ui.language=lang;Ui.applyDefaults();call(w,"applyTheme");require(pages.getTitleAt(1).startsWith("Simulation"),"Localized Simulation tab missing");for(String key:List.of("live.intro","live.echo.blocked","live.gain"))require(!Ui.t(key).equals(key),"Missing locale");}
                call(w,"panic");require(!music.transport.playing()&&!((WarningAudio)get(w,"audio")).armed()&&!((DetectionEngine)get(w,"engine")).running(),"Panic did not stop fixture and music");checks.add("three languages retained; immediate stop stops fixture/music and mutes");
                require(Ui.missing.isEmpty(),"Missing localization: "+Ui.missing);
            }catch(Exception e){throw new RuntimeException(e);}});
            Files.writeString(out.resolve("summary.json"),Json.pretty(Map.of("passed",true,"checks",checks,"java_runtime",System.getProperty("java.runtime.version"),"physical_microphone_opened",false,"physical_audio_opened",false,"AI_calls",0,"scope","Synthetic controller fixtures and real muted PCM transport, not hardware or classification accuracy")));System.out.println("PASS "+checks.size()+" live workspace groups");
        }finally{SwingUtilities.invokeAndWait(()->{if(ref.get()!=null)ref.get().dispatchEvent(new WindowEvent(ref.get(),WindowEvent.WINDOW_CLOSING));});}
    }
}
