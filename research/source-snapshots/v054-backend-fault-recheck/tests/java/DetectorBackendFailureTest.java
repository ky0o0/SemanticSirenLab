package lab;
import javax.swing.*;
import java.awt.event.*;
import java.lang.reflect.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.atomic.*;
import java.util.function.*;

/** Deliberately terminate only this test's actual classifier after a healthy warning. */
public final class DetectorBackendFailureTest {
    private static Object field(Object value,String name)throws Exception{Field f=value.getClass().getDeclaredField(name);f.setAccessible(true);return f.get(value);}
    private static void waitFor(BooleanSupplier ready,long ms)throws Exception{long until=System.nanoTime()+ms*1_000_000L;while(!ready.getAsBoolean()&&System.nanoTime()<until)PacedClock.await(System.nanoTime()+20_000_000L);if(!ready.getAsBoolean())throw new AssertionError("Bounded backend failure condition timed out");}
    public static void main(String[] args)throws Exception{
        System.setProperty("lab.testMode","true");System.setProperty("lab.warningSettingsTest","backend-fault-"+UUID.randomUUID());Path root=Path.of(args[0]),source=root.resolve("samples/detection-v05/artificial-siren-then-silence.wav");String expected="0bb6782b0bc6719614ade99313508a0135905351cdde35e3d27649ef106f87db";
        if(!HexFormat.of().formatHex(java.security.MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(source))).equals(expected))throw new AssertionError("Known public fixture required");
        DetectionWindow[] window={null};Path imported=null;List<ProcessHandle> owned=new ArrayList<>();List<String> checks=new ArrayList<>();long restoredMs=0;double factorAtKill=Double.NaN,restoreSeconds=Double.NaN;
        try{
            SwingUtilities.invokeAndWait(()->{try{Ui.initialize(root);window[0]=new DetectionWindow(root);window[0].importFile(source,false);}catch(Exception e){throw new RuntimeException(e);}});
            AtomicReference<Path> importedPath=new AtomicReference<>();waitFor(()->{try{Path value=(Path)field(window[0],"input");importedPath.set(value);return value!=null;}catch(Exception e){throw new RuntimeException(e);}},15000);imported=importedPath.get();
            WarningAudio audio=(WarningAudio)field(window[0],"audio");WarningState state=(WarningState)field(window[0],"state");audio.music(DetectionWindow.createTestMusic(root),()->state.factor(DetectionWindow.now()));
            SwingUtilities.invokeAndWait(()->{try{((JButton)field(window[0],"startFile")).doClick();}catch(Exception e){throw new RuntimeException(e);}});
            waitFor(()->audio.cueRequests()>0&&state.active()&&Math.abs(audio.appliedFactor()-.5)<1e-6,20000);checks.add("actual recorded-file model warned and silent PCM reached0.5 before fault");
            DetectionEngine engine=(DetectionEngine)field(window[0],"engine");WarningBackend backend=(WarningBackend)field(engine,"backend");Process process=(Process)field(backend,"process");ProcessHandle parent=process.toHandle();
            if(parent.parent().isEmpty()||parent.parent().get().pid()!=ProcessHandle.current().pid())throw new AssertionError("Refuse to terminate a process not created by this test JVM");
            owned.addAll(parent.descendants().toList());owned.add(parent);
            // Windows process-tree enumeration can take time; verify the real
            // warning again immediately before fault timing, not before enumeration.
            waitFor(()->state.active()&&Math.abs(audio.appliedFactor()-.5)<1e-6&&Math.abs(state.factor(DetectionWindow.now())-.5)<1e-6,10000);
            factorAtKill=state.factor(DetectionWindow.now());restoreSeconds=((WarningState.Config)field(window[0],"config")).restoreSeconds();
            long started=System.nanoTime();for(ProcessHandle handle:owned)handle.destroyForcibly();
            AtomicBoolean terminal=new AtomicBoolean();waitFor(()->{try{SwingUtilities.invokeAndWait(()->{try{terminal.set(!((JButton)field(window[0],"stop")).isEnabled());}catch(Exception e){throw new RuntimeException(e);}});return !engine.running()&&terminal.get()&&Math.abs(audio.appliedFactor()-1)<1e-6;}catch(Exception e){throw new RuntimeException(e);}},12000);restoredMs=(System.nanoTime()-started)/1_000_000;
            checks.add("actual Python process loss reached terminal UI and restored internal PCM1");
            AtomicReference<String> status=new AtomicReference<>();SwingUtilities.invokeAndWait(()->{try{status.set(((JLabel)field(window[0],"status")).getText());}catch(Exception e){throw new RuntimeException(e);}});
            if(!status.get().contains("检测错误")||state.active()||audio.cuePlayed()!=0||audio.armed())throw new AssertionError("Backend failure was hidden or output was opened");checks.add("real failure remains error status, no active warning or physical output");
            waitFor(()->owned.stream().noneMatch(ProcessHandle::isAlive),3000);checks.add("only owned classifier process tree terminated and released");
            if(field(engine,"backend")!=null||field(engine,"stream")!=null||field(engine,"capture")!=null)throw new AssertionError("Failed engine retained resources");checks.add("engine backend, input stream and capture references released");
        }finally{SwingUtilities.invokeAndWait(()->{if(window[0]!=null)window[0].dispatchEvent(new WindowEvent(window[0],WindowEvent.WINDOW_CLOSING));});}
        if(imported!=null&&Files.exists(imported)||!Files.exists(source))throw new AssertionError("Failure shutdown did not preserve source or reclaim own import");checks.add("normal close reclaimed owned import while original fixture remains");
        Map<String,Object> proof=new LinkedHashMap<>();proof.put("passed",true);proof.put("checks",checks);proof.put("java_runtime",System.getProperty("java.runtime.version"));proof.put("backend",DetectorBackend.label());proof.put("fixture_sha256",expected);proof.put("software_fault_to_internal_restored_ms",restoredMs);proof.put("state_factor_immediately_before_kill",factorAtKill);proof.put("configured_restore_seconds",restoreSeconds);proof.put("physical_audio_opened",false);proof.put("source_run_intentionally_incomplete",true);proof.put("scope","Actual classifier-process termination after reverified healthy file inference; process-tree enumeration precedes timing; controlled software fault, not spontaneous App crash or physical unplug/acoustic latency");Files.writeString(Path.of(args[1]),Json.pretty(proof));System.out.println("PASS "+checks.size()+" actual model-backend fault recovery checks; software restore "+restoredMs+"ms, no physical audio");
    }
}
