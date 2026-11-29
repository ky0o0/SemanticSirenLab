package lab;
import javax.swing.*;
import java.awt.*;
import java.awt.event.*;
import java.nio.file.*;
import java.util.*;
/** Supplementary actual Swing controls, isolated disk file, close/reopen; no model/audio. */
public final class WarningPreferencesGuiTest {
    private static DetectionWindow window;private static int checks;
    public static void main(String[] args)throws Exception{
        System.setProperty("lab.testMode","true");System.setProperty("lab.startMuted","true");System.setProperty("lab.warningSettingsTest","gui-regression-"+ProcessHandle.current().pid());Path root=Path.of(args[0]);Path file=WarningPreferences.location(root);
        try{
            open(root);SwingUtilities.invokeAndWait(()->{try{
                spinner("siren").setValue(.42);spinner("horn").setValue(.61);spinner("confirm").setValue(3.0);slider("musicVolume").setValue(8);slider("cueVolume").setValue(4);apply();
            }catch(Exception e){throw new RuntimeException(e);}});
            long until=System.nanoTime()+5_000_000_000L;while(System.nanoTime()<until){var p=WarningPreferences.load(file).values();if(Files.exists(file)&&p.config().sirenThreshold()==.42&&p.config().confirmWindows()==3&&p.musicVolume()==8)break;Thread.sleep(20);}
            require(Files.isRegularFile(file));require(WarningPreferences.load(file).values().config().sirenThreshold()==.42);
            SwingUtilities.invokeAndWait(()->{try{spinner("confirm").setValue(2.5);apply();require(((WarningState.Config)field("config")).confirmWindows()==3);require(((JLabel)field("status")).getText().contains("integer"));}catch(Exception e){throw new RuntimeException(e);}});
            close();open(root);
            SwingUtilities.invokeAndWait(()->{try{require(((Number)spinner("siren").getValue()).doubleValue()==.42);require(((Number)spinner("horn").getValue()).doubleValue()==.61);require(((Number)spinner("confirm").getValue()).intValue()==3);require(slider("musicVolume").getValue()==8);require(slider("cueVolume").getValue()==4);require(((JCheckBox)field("mute")).isSelected());require(!((JCheckBox)field("external")).isSelected());require(field("input")==null&&field("music")==null);require(((java.util.List<?>)field("selectedSessions")).isEmpty());}catch(Exception e){throw new RuntimeException(e);}});
            close();Files.writeString(file,"{invalid");open(root);
            SwingUtilities.invokeAndWait(()->{try{require(((Number)spinner("siren").getValue()).doubleValue()==.20);require(((JTextArea)field("events")).getText().contains("Invalid warning preferences"));require(!((WarningAudio)field("audio")).armed());}catch(Exception e){throw new RuntimeException(e);}});
            System.out.println(Json.pretty(Map.of("passed",true,"checks",checks,"scope","isolated Swing apply / invalid integer / close and reopen / corrupt file recovery; actual CUA checked separately","physical_microphone_opened",false,"physical_output_opened",false)));
        }finally{close();Files.deleteIfExists(file);System.clearProperty("lab.warningSettingsTest");}
    }
    private static void open(Path root)throws Exception{SwingUtilities.invokeAndWait(()->{try{Ui.initialize(root);Ui.language="en";Ui.applyDefaults();window=new DetectionWindow(root);}catch(Exception e){throw new RuntimeException(e);}});}
    private static void close()throws Exception{SwingUtilities.invokeAndWait(()->{if(window!=null){window.dispatchEvent(new WindowEvent(window,WindowEvent.WINDOW_CLOSING));window=null;}});}
    private static Object field(String name)throws Exception{var f=DetectionWindow.class.getDeclaredField(name);f.setAccessible(true);return f.get(window);}
    private static JSpinner spinner(String name)throws Exception{return (JSpinner)field(name);}
    private static JSlider slider(String name)throws Exception{return (JSlider)field(name);}
    private static void apply(){for(Component c:children(window.getContentPane()))if(c instanceof JButton b&&b.getText().equals(Ui.t("d.apply"))){b.doClick();return;}throw new AssertionError("Apply control missing");}
    private static java.util.List<Component> children(Container root){var result=new ArrayList<Component>();for(Component c:root.getComponents()){result.add(c);if(c instanceof Container x)result.addAll(children(x));}return result;}
    private static void require(boolean value){if(!value)throw new AssertionError("Warning preferences GUI regression");checks++;}
}
