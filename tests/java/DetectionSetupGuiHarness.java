package lab;
import javax.swing.*;
import java.awt.event.*;
import java.nio.file.*;
import java.util.*;
/** Visible, explicitly labelled missing-environment scenario, local fixture only; hard silent gates. */
public final class DetectionSetupGuiHarness {
    public static void main(String[] args)throws Exception{
        System.setProperty("lab.testMode","true");System.setProperty("lab.startMuted","true");Path source=Path.of(args[0]);Path root=source.resolve(".runtime/d70-visible-missing-setup-"+UUID.randomUUID());Files.createDirectories(root.resolve("config"));Files.copy(source.resolve("config/locales.json"),root.resolve("config/locales.json"));
        SwingUtilities.invokeLater(()->{try{
            Ui.initialize(root);DetectionWindow window=new DetectionWindow(root);window.setTitle("SemanticSirenLab · D70 isolated missing-setup SOFTWARE TEST");window.setVisible(true);window.importFile(root.resolve("not-read.wav"),false);
            javax.swing.Timer deadline=new javax.swing.Timer(120000,e->window.dispatchEvent(new WindowEvent(window,WindowEvent.WINDOW_CLOSING)));deadline.setRepeats(false);deadline.start();window.addWindowListener(new WindowAdapter(){public void windowClosed(WindowEvent e){deadline.stop();}});
        }catch(Exception e){throw new RuntimeException(e);}});
    }
}
