package lab;
import javax.swing.*;
import java.awt.event.*;
import java.nio.file.*;
import java.util.concurrent.*;
import java.lang.reflect.*;
/** Real recorded-model regression: backlogged EDT must still restore at EOF. */
public final class DetectionEofTest {
    private static Object field(Object value,String name)throws Exception{Field f=value.getClass().getDeclaredField(name);f.setAccessible(true);return f.get(value);}
    public static void main(String[] args)throws Exception{
        System.setProperty("lab.testMode","true");System.setProperty("lab.startMuted","true");boolean fresh=args.length>1&&args[1].equals("fresh");Path root=Path.of(args[0]);Path source=root.resolve("samples/esc50-siren.wav");if(!Files.isRegularFile(source))throw new IllegalArgumentException("Licensed regression fixture required");
        DetectionWindow[] window={null};CountDownLatch release=new CountDownLatch(1),blocked=new CountDownLatch(1);Path imported=null;
        try{
            SwingUtilities.invokeAndWait(()->{try{Ui.initialize(root);window[0]=new DetectionWindow(root);window[0].importFile(source,false);}catch(Exception e){throw new RuntimeException(e);}});
            long until=System.nanoTime()+15_000_000_000L;while(System.nanoTime()<until){imported=(Path)field(window[0],"input");if(imported!=null)break;Thread.sleep(50);}if(imported==null)throw new AssertionError("Import failed");
            WarningAudio audio=(WarningAudio)field(window[0],"audio");WarningState state=(WarningState)field(window[0],"state");audio.music(DetectionWindow.createTestMusic(root),()->state.factor(DetectionWindow.now()));
            SwingUtilities.invokeAndWait(()->{try{((JButton)field(window[0],"startFile")).doClick();}catch(Exception e){throw new RuntimeException(e);}});
            if(!fresh){SwingUtilities.invokeLater(()->{blocked.countDown();try{release.await(80,TimeUnit.SECONDS);}catch(InterruptedException e){Thread.currentThread().interrupt();}});
            if(!blocked.await(5,TimeUnit.SECONDS))throw new AssertionError("EDT backlog injection not established");}
            DetectionEngine engine=(DetectionEngine)field(window[0],"engine");Thread inputThread=(Thread)field(engine,"thread");inputThread.join(75000);if(inputThread.isAlive())throw new AssertionError("Bounded real file input thread/finished callback did not finish");
            if(!fresh)PacedClock.await(System.nanoTime()+600_000_000L);release.countDown();SwingUtilities.invokeAndWait(()->{});
            // running=false precedes backend resource closure and the finished callback.
            // Wait for the actual terminal UI update, then for the configured fade.
            boolean[] terminal={false};until=System.nanoTime()+10_000_000_000L;
            while(!terminal[0]&&System.nanoTime()<until){SwingUtilities.invokeAndWait(()->{try{terminal[0]=!((JButton)field(window[0],"stop")).isEnabled();}catch(Exception e){throw new RuntimeException(e);}});Thread.sleep(20);}
            if(!terminal[0])throw new AssertionError("No actual terminal UI callback after worker close");
            until=System.nanoTime()+5_000_000_000L;while(Math.abs(audio.appliedFactor()-1)>1e-6&&System.nanoTime()<until)Thread.sleep(20);
            if(state.active()||Math.abs(audio.appliedFactor()-1)>1e-6)throw new AssertionError("EOF after queued positive scores failed to restore music: active="+state.active()+", factor="+audio.appliedFactor()+", music="+audio.musicPlaying()+", "+audio.status());
            if((fresh?audio.cueRequests()<1:audio.cueRequests()!=0)||audio.cuePlayed()!=0||audio.musicFrames()<=0)throw new AssertionError(fresh?"Expected fresh actual-model silent cue and PCM":"Stale queued model scores must not request a late cue; silent PCM must continue");
            System.out.println(fresh?"PASS fresh real-model EOF: cue observed, music restored, physical playback=0":"PASS real-model EOF with deliberately backlogged EDT: stale cues suppressed, music restored, physical playback=0");
        }finally{release.countDown();SwingUtilities.invokeAndWait(()->{if(window[0]!=null)window[0].dispatchEvent(new WindowEvent(window[0],WindowEvent.WINDOW_CLOSING));});if(imported!=null)Files.deleteIfExists(imported);}
    }
}
