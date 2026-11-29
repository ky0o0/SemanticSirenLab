package lab;
import javax.swing.*;
import java.awt.event.*;
import java.lang.reflect.*;
import java.nio.file.*;
import java.util.*;

/** Actual licensed file import, immediate panic, and restart on the real Swing queue. No AI/audio. */
public final class DetectionImportCancelTest {
    static Object field(Object target,String name)throws Exception{Field f=target.getClass().getDeclaredField(name);f.setAccessible(true);return f.get(target);}
    static void idle(DetectionWindow window)throws Exception{long deadline=System.nanoTime()+10_000_000_000L;boolean[] busy={true};while(System.nanoTime()<deadline){SwingUtilities.invokeAndWait(()->{try{busy[0]=((ProcessTask)field(window,"importer")).busy()||((ProcessTask)field(window,"musicImporter")).busy();}catch(Exception e){throw new RuntimeException(e);}});if(!busy[0])return;Thread.sleep(20);}throw new AssertionError("Import completion did not reach UI");}
    public static void main(String[] args)throws Exception{
        System.setProperty("lab.testMode","true");System.setProperty("lab.startMuted","true");System.setProperty("lab.warningSettingsTest","d70-import-"+UUID.randomUUID());Path root=Path.of(args[0]),source=root.resolve("samples/esc50-siren.wav");if(!Files.isRegularFile(source))throw new IllegalArgumentException("Licensed local ESC siren fixture required; do not substitute microphone");DetectionWindow[] window={null};List<String> checks=new ArrayList<>();
        try{
            SwingUtilities.invokeAndWait(()->{try{Ui.initialize(root);Ui.language="en";window[0]=new DetectionWindow(root);}catch(Exception e){throw new RuntimeException(e);}});
            SwingUtilities.invokeAndWait(()->{try{window[0].importFile(source,false);Method panic=DetectionWindow.class.getDeclaredMethod("panic");panic.setAccessible(true);panic.invoke(window[0]);}catch(Exception e){throw new RuntimeException(e);}});idle(window[0]);
            if(field(window[0],"input")!=null||((DetectionCache)field(window[0],"cache")).pendingFiles()!=0)throw new AssertionError("Cancelled import installed input or leaked partial cache");checks.add("immediate panic cancels actual environment import and discards partial cache");
            SwingUtilities.invokeAndWait(()->window[0].importFile(source,false));idle(window[0]);if(!(field(window[0],"input") instanceof Path path)||!Files.isRegularFile(path))throw new AssertionError("Actual environment import did not restart");checks.add("same window successfully imports actual file after cancellation");
            SwingUtilities.invokeAndWait(()->{try{window[0].importFile(source,true);Method panic=DetectionWindow.class.getDeclaredMethod("panic");panic.setAccessible(true);panic.invoke(window[0]);}catch(Exception e){throw new RuntimeException(e);}});idle(window[0]);if(field(window[0],"music")!=null||((DetectionCache)field(window[0],"cache")).pendingFiles()!=1)throw new AssertionError("Music cancellation changed prior input or retained partial output");checks.add("music import panic cancels independently and preserves completed environment input");
            SwingUtilities.invokeAndWait(()->window[0].importFile(source,true));idle(window[0]);if(!(field(window[0],"music") instanceof Path music)||!Files.isRegularFile(music)||((WarningAudio)field(window[0],"audio")).armed())throw new AssertionError("Music import restart or silent state failed");checks.add("music import restarts successfully, output remains unarmed");
            Path existing=(Path)field(window[0],"input");
            SwingUtilities.invokeAndWait(()->{try{Field simulation=DetectionWindow.class.getDeclaredField("fullSimulation");simulation.setAccessible(true);simulation.setBoolean(window[0],true);window[0].importFile(source,false);}catch(Exception e){throw new RuntimeException(e);}});
            if(((ProcessTask)field(window[0],"importer")).busy()||!existing.equals(field(window[0],"input"))||!((JLabel)field(window[0],"status")).getText().equals(Ui.t("d.stop.first")))throw new AssertionError("Full simulation tail allowed a new source to replace synchronized input");checks.add("explicit simulated tail state rejects source replacement after detector EOF; no AI fixture claimed");
        }finally{SwingUtilities.invokeAndWait(()->{if(window[0]!=null)window[0].dispatchEvent(new WindowEvent(window[0],WindowEvent.WINDOW_CLOSING));});System.clearProperty("lab.warningSettingsTest");}
        Path out=Path.of(args[1]);Files.createDirectories(out.getParent());Files.writeString(out,Json.pretty(Map.of("passed",true,"checks",checks,"java_runtime",System.getProperty("java.runtime.version"),"model_loaded",false,"physical_audio_opened",false,"actual_visible_CUA",false,"scope","Actual auxiliary-environment PCM import and Swing action, not AI or hearing")));System.out.println("PASS "+checks.size()+" actual import panic/restart checks");
    }
}
