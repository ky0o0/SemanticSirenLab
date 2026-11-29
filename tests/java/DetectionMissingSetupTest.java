package lab;
import javax.swing.*;
import java.awt.event.*;
import java.lang.reflect.*;
import java.nio.file.*;
import java.util.*;

/** Controlled project-local root with no Python installation; never renames the real environment. */
public final class DetectionMissingSetupTest {
    static Object field(Object target,String name)throws Exception{Field f=target.getClass().getDeclaredField(name);f.setAccessible(true);return f.get(target);}
    public static void main(String[] args)throws Exception{
        System.setProperty("lab.testMode","true");System.setProperty("lab.startMuted","true");Path source=Path.of(args[0]),folder=source.resolve(".runtime/d70-missing-setup-"+UUID.randomUUID());Files.createDirectories(folder.resolve("config"));Files.copy(source.resolve("config/locales.json"),folder.resolve("config/locales.json"));DetectionWindow[] window={null};List<String> checks=new ArrayList<>();
        try{
            SwingUtilities.invokeAndWait(()->{try{Ui.initialize(folder);Ui.language="en";window[0]=new DetectionWindow(folder);}catch(Exception e){throw new RuntimeException(e);}});
            for(boolean music:new boolean[]{false,true}){
                SwingUtilities.invokeAndWait(()->window[0].importFile(folder.resolve("not-read.wav"),music));
                long deadline=System.nanoTime()+3_000_000_000L;String[] status={""};
                while(System.nanoTime()<deadline){SwingUtilities.invokeAndWait(()->{try{status[0]=((JLabel)field(window[0],"status")).getText();}catch(Exception e){throw new RuntimeException(e);}});if(status[0].contains("DetectionSetup.cmd"))break;Thread.sleep(20);}
                if(!status[0].contains("DetectionSetup.cmd")||!status[0].contains("FirstSetup.cmd"))throw new AssertionError("Missing-environment import must explain source/native setup instead of generic failure: "+status[0]);
                if(((ProcessTask)field(window[0],music?"musicImporter":"importer")).busy()||((DetectionCache)field(window[0],"cache")).pendingFiles()!=0||field(window[0],"input")!=null||field(window[0],"music")!=null)throw new AssertionError("Missing setup created work or partial import");checks.add((music?"music":"environment")+" import gives source/native setup instructions without task or cache allocation");
            }
            // Empty file tests presence only; it is never executed and is not a copied venv.
            Path marker=folder.resolve(".venv-yamnet/Scripts/python.exe");Files.createDirectories(marker.getParent());Files.createFile(marker);
            for(boolean music:new boolean[]{false,true}){
                SwingUtilities.invokeAndWait(()->window[0].importFile(folder.resolve("not-read.wav"),music));String[] message={""};SwingUtilities.invokeAndWait(()->{try{message[0]=((JLabel)field(window[0],"status")).getText();}catch(Exception e){throw new RuntimeException(e);}});
                if(!message[0].equals(Ui.t("d.setup.incomplete"))||((ProcessTask)field(window[0],music?"musicImporter":"importer")).busy()||((DetectionCache)field(window[0],"cache")).pendingFiles()!=0)throw new AssertionError("Missing preparation script did not block before process/cache creation");checks.add((music?"music":"environment")+" import rejects missing script before executing dummy marker or allocating cache");
            }
            if(((WarningAudio)field(window[0],"audio")).armed()||!((JCheckBox)field(window[0],"mute")).isSelected()||!((JButton)field(window[0],"startMic")).isEnabled())throw new AssertionError("Physical control enabled in missing-setup test");checks.add("missing setup preserves explicit mute and manual microphone entry");
        }finally{SwingUtilities.invokeAndWait(()->{if(window[0]!=null)window[0].dispatchEvent(new WindowEvent(window[0],WindowEvent.WINDOW_CLOSING));});}
        Path out=Path.of(args[1]);Files.createDirectories(out.getParent());Files.writeString(out,Json.pretty(Map.of("passed",true,"checks",checks,"java_runtime",System.getProperty("java.runtime.version"),"actual_Swing",true,"actual_visible_CUA",false,"physical_audio_opened",false,"model_loaded",false,"real_environment_modified",false)));System.out.println("PASS "+checks.size()+" isolated missing-setup Swing checks");
    }
}
