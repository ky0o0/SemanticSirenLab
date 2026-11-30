package lab;
import javax.swing.*;
import javax.sound.sampled.*;
import java.nio.file.*;
import java.lang.reflect.*;
import java.util.*;
import java.io.*;
import java.security.*;
import java.util.concurrent.atomic.*;

/** One actual short-file AI run through App callbacks. Always silent, never a microphone. */
public final class LiveLevelGuiHarness {
    static Object get(Object o,String name)throws Exception{Field f=o.getClass().getDeclaredField(name);f.setAccessible(true);return f.get(o);}
    static void set(Object o,String name,Object v)throws Exception{Field f=o.getClass().getDeclaredField(name);f.setAccessible(true);f.set(o,v);}
    static void check(boolean ok,String why){if(!ok)throw new AssertionError(why);}
    public static void main(String[] args)throws Exception{
        Path root=Path.of(args[0]).toAbsolutePath(),out=Path.of(args[1]).toAbsolutePath();check(!Files.exists(out),"Choose new evidence directory");Files.createDirectories(out);
        System.setProperty("lab.testMode","true");System.setProperty("lab.startMuted","true");System.setProperty("lab.warningSettingsTest","levels-d110");Ui.initialize(root);
        PresetAudio.Entry entry=PresetAudio.load(root).defaultEntry();Path source=PresetAudio.verify(root,entry,()->false);byte[] pcm;
        try(AudioInputStream raw=AudioSystem.getAudioInputStream(source.toFile());AudioInputStream in=AudioSystem.getAudioInputStream(AudioEngine.STEREO,raw)){pcm=in.readNBytes(88777*4);}
        check(pcm.length==88777*4,"Local source too short");Path excerpt=out.resolve("local-recording-excerpt.wav");try(AudioInputStream in=new AudioInputStream(new ByteArrayInputStream(pcm),AudioEngine.STEREO,pcm.length/4)){AudioSystem.write(in,AudioFileFormat.Type.WAVE,excerpt.toFile());}
        AtomicReference<DetectionWindow> ref=new AtomicReference<>();
        try{
            SwingUtilities.invokeAndWait(()->{try{DetectionWindow w=new DetectionWindow(root);ref.set(w);w.setTitle("SemanticSirenLab [SILENT FILE VERIFICATION - NO MICROPHONE]");set(w,"input",excerpt);set(w,"originalInput",excerpt);Method select=DetectionWindow.class.getDeclaredMethod("setPresetSelection",PresetAudio.Entry.class);select.setAccessible(true);select.invoke(w,PresetAudio.CUSTOM);((JLabel)get(w,"inputLabel")).setText("Controlled existing-recording excerpt (not microphone)");w.setVisible(true);Method start=DetectionWindow.class.getDeclaredMethod("start",boolean.class);start.setAccessible(true);start.invoke(w,false);}catch(Exception e){throw new RuntimeException(e);}});
            long until=System.nanoTime()+80_000_000_000L;DetectionEngine engine;
            do{Thread.sleep(100);engine=(DetectionEngine)get(ref.get(),"engine");}while(engine!=null&&engine.running()&&System.nanoTime()<until);
            check(engine!=null&&!engine.running()&&!engine.microphone(),"File engine did not finish safely");SwingUtilities.invokeAndWait(()->{});Thread.sleep(250);SwingUtilities.invokeAndWait(()->{});
            LiveMonitorView view=(LiveMonitorView)get(ref.get(),"liveChart");LiveMonitorView.Snapshot s=view.snapshot();check(s.levels().size()==101,"Missing actual input blocks");check(!s.scores().isEmpty(),"No actual AI scores arrived");long previous=0;StringBuilder csv=new StringBuilder("start_frame,end_frame,rms_dbfs,peak_dbfs,echo_suppressed\n");
            for(var row:s.levels()){
                check(row.startFrame()==previous,"Telemetry frame gap");previous=row.endFrame();double sum=0,peak=0;for(long frame=row.startFrame();frame<row.endFrame();frame++)for(int c=0;c<2;c++){int at=(int)frame*4+c*2;short v=(short)((pcm[at]&255)|(pcm[at+1]<<8));double x=v/32768.;sum+=x*x;peak=Math.max(peak,Math.abs(x));}double rms=sum==0?Double.NEGATIVE_INFINITY:10*Math.log10(sum/((row.endFrame()-row.startFrame())*2));double pk=peak==0?Double.NEGATIVE_INFINITY:20*Math.log10(peak);check(Double.compare(rms,row.rmsDbfs())==0||Math.abs(rms-row.rmsDbfs())<1e-8,"RMS differs from independent integer PCM calculation");check(Double.compare(pk,row.peakDbfs())==0||Math.abs(pk-row.peakDbfs())<1e-8,"Peak differs");csv.append(row.startFrame()+","+row.endFrame()+","+row.rmsDbfs()+","+row.peakDbfs()+","+row.echoSuppressed()+"\n");
            }
            check(previous==88777,"Padded tail appeared as captured level");WarningAudio audio=(WarningAudio)get(ref.get(),"audio");check(!audio.armed()&&audio.cuePlayed()==0,"Physical output enabled");
            Files.writeString(out.resolve("levels.csv"),csv);Files.writeString(out.resolve("verification.json"),Json.pretty(Map.of("passed",true,"actual_recorded_file_inference",true,"natural_input_frames",88777,"actual_PCM_level_blocks",101,"actual_AI_score_rows",s.scores().size(),"all_level_points_match_independent_PCM",true,"artificial_tail_excluded_from_levels",true,"physical_microphone_opened",false,"physical_audio_opened",false,"scope","One2.013s excerpt of existing local preset, actual App callbacks; not microphone/earphone/physical SPL acceptance")));
            System.out.println("PASS actual file levels101blocks / AI"+s.scores().size()+"; silent GUI retained for visual check");
        }catch(Throwable failure){SwingUtilities.invokeAndWait(()->{if(ref.get()!=null)ref.get().dispatchEvent(new java.awt.event.WindowEvent(ref.get(),java.awt.event.WindowEvent.WINDOW_CLOSING));});throw failure;}
    }
}
