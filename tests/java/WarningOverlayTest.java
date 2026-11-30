package lab;
import javax.swing.*;
import java.awt.*;
import java.awt.event.*;
import java.awt.image.*;
import java.nio.file.*;
import java.lang.reflect.*;
import java.security.*;
import java.util.*;
import java.util.List;

/** Actual Swing paint checks, distinct from visible CUA verification. No audio or AI. */
public final class WarningOverlayTest {
    static Object field(Object value,String name)throws Exception{Field f=value.getClass().getDeclaredField(name);f.setAccessible(true);return f.get(value);}
    static void require(boolean value,String message){if(!value)throw new AssertionError(message);}
    static void layout(Container c){c.doLayout();for(Component child:c.getComponents())if(child instanceof Container n)layout(n);}
    static BufferedImage paint(JComponent c){BufferedImage image=new BufferedImage(c.getWidth(),c.getHeight(),BufferedImage.TYPE_INT_RGB);Graphics2D g=image.createGraphics();c.paint(g);g.dispose();return image;}
    static int red(BufferedImage image){int longest=0;for(int x=0;x<image.getWidth();x++){int run=0;for(int y=0;y<image.getHeight();y++){Color c=new Color(image.getRGB(x,y));if(c.getRed()>c.getGreen()+40&&Math.abs(c.getGreen()-c.getBlue())<15){run++;longest=Math.max(longest,run);}else run=0;}}return longest;}
    public static void main(String[] args)throws Exception{
        System.setProperty("lab.testMode","true");System.setProperty("lab.startMuted","true");System.setProperty("lab.warningSettingsTest","overlay-"+UUID.randomUUID());Path root=Path.of(args[0]),directory=Path.of(args[1]),output=Path.of(args[2]);Ui.initialize(root);var bundle=HearingRun.read(directory);byte[] before=MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(directory.resolve("scores.csv")));List<String> checks=new ArrayList<>();
        SwingUtilities.invokeAndWait(()->{DetectionWindow window=null;try{window=new DetectionWindow(root);window.addNotify();window.setSize(1280,940);Method load=DetectionWindow.class.getDeclaredMethod("loadHearing",HearingRun.Bundle.class);load.setAccessible(true);load.invoke(window,bundle);HearingView view=(HearingView)field(window,"hearing");layout(window);view.graphSplit.setDividerLocation(.55);layout(window);view.position(0);
            JComponent upper=view.levelCanvas(),lower=view.savedScores.canvas;require(upper.getWidth()==lower.getWidth(),"Overlay axes widths differ");
            var intervals=HearingRun.warningIntervals(bundle);require(!intervals.isEmpty(),"Actual warning intervals missing");long middle=(intervals.get(0).start()+intervals.get(0).end())/2;int x=HearingTimeAxis.x(middle,bundle.frames(),upper.getWidth());
            view.position(middle);require(view.phaseKey().equals("hear.ducked"),"Active interval status lost");if(intervals.get(0).end()<bundle.frames()){view.position(intervals.get(0).end());require(view.factor()<.51&&view.phaseKey().equals("hear.restoring"),"Low-gain early recovery mislabeled as active warning");}view.position(bundle.frames());require(view.atEnd()&&view.phaseKey().equals("hear.finished"),"EOF still labeled as active warning or recovery");view.position(0);checks.add("actual active-state boundaries distinguish warning, low-gain recovery and EOF");
            BufferedImage a=paint(upper),b=paint(lower);require(red(a)>20&&red(b)>20,"Default red markers missing");int upperShade=a.getRGB(x,38),lowerShade=b.getRGB(x,28);
            view.showMarkers.doClick();BufferedImage noMarkers=paint(upper),noMarkersLower=paint(lower);require(red(noMarkers)<3&&red(noMarkersLower)<3,"Marker switch did not hide both plots: upper="+red(noMarkers)+", lower="+red(noMarkersLower));require(noMarkers.getRGB(x,38)==upperShade&&noMarkersLower.getRGB(x,28)==lowerShade,"Marker switch changed warning shading");checks.add("red markers hide in both actual plots independently of bands");
            view.showBands.doClick();BufferedImage clean=paint(upper),cleanLower=paint(lower);require(clean.getRGB(x,38)!=upperShade&&cleanLower.getRGB(x,28)!=lowerShade,"Band switch did not remove both shades");checks.add("band switch independently removes warning shading in both plots");
            view.showMarkers.doClick();require(red(paint(upper))>20&&red(paint(lower))>20,"Markers cannot be restored without bands");require(paint(upper).getRGB(x,38)==clean.getRGB(x,38),"Restoring markers restored bands too");view.showBands.doClick();checks.add("markers and bands restore independently without changing progress");
            require(view.cursorFrame()==0&&view.savedScores.cursorFrame()==0,"Display controls changed playback position");JComboBox<?> mode=(JComboBox<?>)field(window,"duckMode");mode.setSelectedIndex(1);require(((HearingRun.Ducking)field(window,"ducking")).mode().equals("adaptive"),"Adaptive UI not applied");mode.setSelectedIndex(0);require(((HearingRun.Ducking)field(window,"ducking")).mode().equals("fixed"),"Fixed mode unavailable");checks.add("fixed and adaptive controls remain selectable; overlay actions do not seek or infer");
            require(!((WarningAudio)field(window,"audio")).armed(),"Explicit mute lost");
        }catch(Exception e){throw new RuntimeException(e);}finally{if(window!=null)window.dispatchEvent(new WindowEvent(window,WindowEvent.WINDOW_CLOSING));}});
        require(Arrays.equals(before,MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(directory.resolve("scores.csv")))),"Saved score bytes changed");checks.add("original actual score CSV untouched; no model or physical sound");Files.createDirectories(output.getParent());Files.writeString(output,Json.pretty(Map.of("passed",true,"checks",checks,"java_runtime",System.getProperty("java.runtime.version"),"new_inference_calls",0,"physical_audio_opened",false,"actual_visible_CUA",false)));System.out.println("PASS "+checks.size()+" independent shared-overlay/control groups");
    }
}
