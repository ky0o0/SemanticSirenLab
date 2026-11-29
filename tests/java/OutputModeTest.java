package lab;
import javax.swing.*;
import javax.sound.sampled.*;
import java.awt.event.*;
import java.io.*;
import java.lang.reflect.*;
import java.nio.file.*;
import java.util.*;
import java.util.List;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;

/** Targeted startup/mute checks. Simulated output lines, no physical sound or AI. */
public final class OutputModeTest {
    static Object field(Object value,String name)throws Exception{Field f=value.getClass().getDeclaredField(name);f.setAccessible(true);return f.get(value);}
    static void require(boolean value,String message){if(!value)throw new AssertionError(message);}
    static SourceDataLine line(ByteArrayOutputStream data){return(SourceDataLine)Proxy.newProxyInstance(OutputModeTest.class.getClassLoader(),new Class<?>[]{SourceDataLine.class},(proxy,method,args)->switch(method.getName()){
        case "write"->{int n=(Integer)args[2];synchronized(data){data.write((byte[])args[0],(Integer)args[1],n);}yield n;}
        case "isOpen"->false;
        case "stop","flush","close"->null;
        default->throw new AssertionError("Unexpected software line call: "+method.getName());
    });}
    static void waitUntil(java.util.function.BooleanSupplier done)throws Exception{long end=System.nanoTime()+3_000_000_000L;while(!done.getAsBoolean()&&System.nanoTime()<end)Thread.sleep(5);require(done.getAsBoolean(),"Software audio check timeout");}
    public static void main(String[] args)throws Exception{
        Path source=Path.of(args[0]),output=Path.of(args[1]);Files.createDirectories(output);List<String> checks=new ArrayList<>();
        for(boolean test:new boolean[]{false,true}){
            Path isolated=output.resolve(test?"development-mode":"normal-mode");Files.createDirectories(isolated.resolve("config"));Files.copy(source.resolve("config/locales.json"),isolated.resolve("config/locales.json"));
            System.setProperty("lab.testMode",Boolean.toString(test));System.clearProperty("lab.startMuted");System.setProperty("lab.warningSettingsTest","output-mode-"+UUID.randomUUID());
            SwingUtilities.invokeAndWait(()->{DetectionWindow window=null;try{
                Ui.initialize(isolated);window=new DetectionWindow(isolated);JCheckBox mute=(JCheckBox)field(window,"mute");WarningAudio audio=(WarningAudio)field(window,"audio");
                require(mute.isEnabled()&&!mute.isSelected()&&audio.armed(),"Default output unavailable in mode "+test);
                require(field(window,"engine")==null&&!audio.musicPlaying()&&audio.cueRequests()==0,"Startup began detection or sound");
                for(String name:new String[]{"musicTrack","environmentTrack","resultTrack"})require(!((AudioTrackPanel)field(window,name)).transport.playing(),"Startup played "+name);
                require(((JButton)field(window,"startMic")).isEnabled(),"Manual microphone control unavailable");checks.add((test?"development":"normal")+" startup: output enabled, mute unchecked; no playback or microphone start");
                mute.doClick();require(!audio.armed()&&mute.isSelected(),"Mute did not apply");mute.doClick();require(audio.armed()&&!mute.isSelected(),"Unmute did not restore manual output");checks.add((test?"development":"normal")+" mute is freely reversible; no mode-specific output lock");
                double level=(Double)field(window,"previewLevel");require(level==.1,"Initial audition volume not10 percent");((JSpinner)field(window,"environmentSpl")).setValue(110.);require((Double)field(window,"previewLevel")==level,"Simulated SPL changed physical audition gain");checks.add((test?"development":"normal")+" audition starts10percent; simulated SPL cannot raise physical gain");
                Method panic=DetectionWindow.class.getDeclaredMethod("panic");panic.setAccessible(true);panic.invoke(window);require(mute.isSelected()&&!audio.armed(),"Immediate stop did not mute output");checks.add((test?"development":"normal")+" immediate stop mutes output and clears playback permission");
            }catch(Exception failure){throw new RuntimeException(failure);}finally{if(window!=null)window.dispatchEvent(new WindowEvent(window,WindowEvent.WINDOW_CLOSING));}});
        }
        System.setProperty("lab.testMode","true");AtomicInteger opened=new AtomicInteger();ByteArrayOutputStream cueData=new ByteArrayOutputStream();CountDownLatch finished=new CountDownLatch(1);
        try(WarningAudio audio=new WarningAudio(()->{opened.incrementAndGet();return line(cueData);})){audio.volumes(.1,.1);audio.armed(true);require(audio.armed(),"testMode still forces mute");audio.cue(WarningAudio.builtinCue(),()->{},finished::countDown);require(finished.await(3,TimeUnit.SECONDS),"Cue proxy did not finish");require(opened.get()==1&&cueData.size()==WarningAudio.builtinCue().length,"Development mode cue blocked or incomplete");byte[] pcm=cueData.toByteArray();int peak=0;for(int i=0;i<pcm.length;i+=2)peak=Math.max(peak,Math.abs((short)((pcm[i]&255)|(pcm[i+1]<<8))));require(peak<=493&&peak>0,"10percent cue gain not respected");}
        checks.add("testMode permits real cue path through software output proxy at10percent gain");
        Path music=output.resolve("synthetic.wav");SimulationTest.wav(music,1,5000);AtomicBoolean enabled=new AtomicBoolean(false);AtomicReference<String> error=new AtomicReference<>();ByteArrayOutputStream musicData=new ByteArrayOutputStream();
        try(PcmTransport player=new PcmTransport(enabled::get,()->null,()->.1,()->1,error::set,d->{opened.incrementAndGet();return line(musicData);})){player.load(music);player.play(false);waitUntil(()->player.position()>0);require(opened.get()==1,"Explicit mute opened a line");player.pause();player.seek(0);enabled.set(true);player.play(false);waitUntil(()->musicData.size()>0);player.pause();require(error.get()==null&&opened.get()>=2,"testMode blocked manually enabled track path");}
        checks.add("testMode track transport follows explicit mute setting, software line only");
        DetectionEngine detector=new DetectionEngine(source,new DetectionEngine.Listener(){public void score(WarningBackend.Score s,double t){}public void status(String t){}public void finished(String t){}});
        try{detector.start(null,null,false);throw new AssertionError("Implicit microphone accepted");}catch(IllegalStateException expected){require(!detector.running(),"Implicit microphone started worker");}finally{detector.close();}
        checks.add("microphone cannot start without an explicit manual request");
        Files.writeString(output.resolve("summary.json"),Json.pretty(Map.of("passed",true,"checks",checks,"java_runtime",System.getProperty("java.runtime.version"),"physical_audio_opened",false,"physical_microphone_opened",false,"model_loaded",false,"software_output_lines_only",true)));System.out.println("PASS "+checks.size()+" startup/mute/output checks; no physical sound or AI");
    }
}
