package lab;
import javax.swing.*;
import java.awt.*;
import java.lang.reflect.*;
import java.nio.file.*;
import java.util.*;
import java.util.function.*;
/** Visible CUA harness: clearly labelled software injection, no model/device output. */
public final class WarningOutputRecoveryVisibleTest {
    private static Object field(Object value,String name)throws Exception{Field f=value.getClass().getDeclaredField(name);f.setAccessible(true);return f.get(value);}
    @SuppressWarnings("unchecked") public static void main(String[] args)throws Exception{
        System.setProperty("lab.testMode","true");System.setProperty("lab.startMuted","true");System.setProperty("lab.warningSettingsTest","visible-fault-"+UUID.randomUUID());Path root=Path.of(args[0]);
        SwingUtilities.invokeAndWait(()->{try{
            Ui.initialize(root);DetectionWindow window=new DetectionWindow(root);window.setTitle("SemanticSirenLab · SOFTWARE FAULT TEST · no microphone or sound");
            JPanel north=(JPanel)((BorderLayout)window.getContentPane().getLayout()).getLayoutComponent(BorderLayout.NORTH);JButton inject=new JButton("Inject software output error");north.add(Main.row(new JLabel("TEST HARNESS: synthetic state; no model, microphone or sound"),inject));
            inject.addActionListener(event->{try{WarningState state=(WarningState)field(window,"state");long now=DetectionWindow.now();state.observe(.9,0,now);state.observe(.9,0,now+1);WarningAudio audio=(WarningAudio)field(window,"audio");((Consumer<String>)field(audio,"failureListener")).accept("Software-only injected output error; no audio device was opened");inject.setEnabled(false);}catch(Exception failure){throw new RuntimeException(failure);}});
            window.setVisible(true);
        }catch(Exception failure){throw new RuntimeException(failure);}});
    }
}
