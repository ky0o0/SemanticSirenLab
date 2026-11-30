package lab;
import javax.swing.*;
import java.nio.file.*;
/** Actual background loading only. No recording, file detection, cue or sound output. */
public final class ModelPreloadGuiHarness {
 public static void main(String[] args)throws Exception{System.setProperty("lab.testMode","true");System.setProperty("lab.startMuted","true");System.setProperty("lab.preloadInTest","true");Ui.initialize(Path.of(args[0]));SwingUtilities.invokeAndWait(()->{try{DetectionWindow w=new DetectionWindow(Path.of(args[0]));w.setTitle("SemanticSirenLab [SILENT MODEL PRELOAD - NO MICROPHONE]");w.setVisible(true);}catch(Exception e){throw new RuntimeException(e);}});}
}
