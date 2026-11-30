package lab;
import javax.swing.*;
import java.nio.file.*;
import java.lang.reflect.*;
import java.util.*;

/** Only displays the actual short-file run already measured. Zero new inference or capture. */
public final class LiveLevelReplayHarness {
    public static void main(String[] args)throws Exception{
        Path root=Path.of(args[0]),saved=Path.of(args[1]);System.setProperty("lab.testMode","true");System.setProperty("lab.startMuted","true");Ui.initialize(root);
        var rows=WarningReplay.read(saved.resolve("raw-scores.csv"));var replay=WarningReplay.replay(rows,WarningPreferences.defaults().config());
        SwingUtilities.invokeAndWait(()->{try{
            DetectionWindow w=new DetectionWindow(root);w.setTitle("SemanticSirenLab [SAVED FILE DATA - NO MICROPHONE / NO NEW AI]");Field f=DetectionWindow.class.getDeclaredField("liveChart");f.setAccessible(true);LiveMonitorView view=(LiveMonitorView)f.get(w);
            List<String> levels=Files.readAllLines(saved.resolve("levels.csv"));for(String line:levels.subList(1,levels.size())){String[] c=line.split(",");view.level(new InputLevel.Sample(Long.parseLong(c[0]),Long.parseLong(c[1]),Double.parseDouble(c[2]),Double.parseDouble(c[3]),Boolean.parseBoolean(c[4])));}
            for(int i=0;i<rows.rows().size();i++){var score=rows.rows().get(i);var event=replay.events().get(i);view.add(score.siren(),score.horn(),score.frame(),event.active(),event.cue());}view.thresholds(.2,.2);
            Field label=DetectionWindow.class.getDeclaredField("status");label.setAccessible(true);((JLabel)label.get(w)).setText("Saved real file measurement · no microphone / no new inference");w.setVisible(true);
            if(view.snapshot().levels().size()!=101||view.snapshot().scores().size()!=3)throw new AssertionError("Expected101 actual blocks and3 unpadded score contexts");
        }catch(Exception e){throw new RuntimeException(e);}});
    }
}
