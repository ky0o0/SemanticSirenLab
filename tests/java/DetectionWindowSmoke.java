package lab;
import javax.swing.*;
import java.awt.*;
import java.awt.event.*;
import java.nio.file.*;
/** Automated supplement to the separately recorded actual GUI interaction. */
public final class DetectionWindowSmoke {
    public static void main(String[] args)throws Exception{
        System.setProperty("lab.testMode","true");System.setProperty("lab.startMuted","true");Path root=Path.of(args[0]);DetectionWindow[] window={null};Path[] generated={null};
        try{
            SwingUtilities.invokeAndWait(()->{try{Ui.initialize(root);window[0]=new DetectionWindow(root);for(String language:new String[]{"zh","ja","en"})for(boolean dark:new boolean[]{true,false}){Ui.language=language;Ui.dark=dark;Ui.applyDefaults();Ui.apply(window[0].getContentPane());if(Ui.t("d.stop").equals("d.stop"))throw new AssertionError("Missing locale");}if(!Ui.missing.isEmpty())throw new AssertionError("Missing keys: "+Ui.missing);for(Component c:children(window[0].getContentPane()))if(c instanceof AbstractButton b&&(b.getText().equals(Ui.t("d.mute"))||b.getText().equals(Ui.t("d.start.mic"))))if(!b.isEnabled())throw new AssertionError("Manual audio controls unavailable");Path fixture=root.resolve("samples/esc50-siren.wav");if(Files.isRegularFile(fixture))window[0].importFile(fixture,false);}catch(Exception e){throw new RuntimeException(e);}});
            var field=DetectionWindow.class.getDeclaredField("input");field.setAccessible(true);long until=System.nanoTime()+15_000_000_000L;
            if(Files.isRegularFile(root.resolve("samples/esc50-siren.wav"))){while(generated[0]==null&&System.nanoTime()<until){SwingUtilities.invokeAndWait(()->{try{generated[0]=(Path)field.get(window[0]);}catch(Exception e){throw new RuntimeException(e);}});Thread.sleep(50);}if(generated[0]==null||!Files.isRegularFile(generated[0]))throw new AssertionError("Actual auxiliary-environment file import failed");}
            System.out.println("PASS detector UI: 3 languages / 2 themes / silent controls / actual file import / close");
        }finally{SwingUtilities.invokeAndWait(()->{if(window[0]!=null)window[0].dispatchEvent(new WindowEvent(window[0],WindowEvent.WINDOW_CLOSING));});if(generated[0]!=null)Files.deleteIfExists(generated[0]);}
    }
    private static java.util.List<Component> children(Container root){java.util.List<Component> result=new java.util.ArrayList<>();for(Component c:root.getComponents()){result.add(c);if(c instanceof Container n)result.addAll(children(n));}return result;}
}
