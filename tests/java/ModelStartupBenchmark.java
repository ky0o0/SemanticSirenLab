package lab;
import javax.swing.*;
import java.awt.event.*;
import java.nio.file.*;
import java.lang.reflect.*;
import java.util.*;
import java.util.concurrent.atomic.*;

/** Common old/new-JAR harness; explicit file starts, muted cues, no microphone. */
public final class ModelStartupBenchmark {
    static Object get(Object o,String name)throws Exception{Field f=o.getClass().getDeclaredField(name);f.setAccessible(true);return f.get(o);}
    static void set(Object o,String name,Object value)throws Exception{Field f=o.getClass().getDeclaredField(name);f.setAccessible(true);f.set(o,value);}
    static void call(Object o,String name)throws Exception{Method m=o.getClass().getDeclaredMethod(name);m.setAccessible(true);m.invoke(o);}
    static double ms(long a,long b){return (b-a)/1e6;}
    public static void main(String[] args)throws Exception{
        Path root=Path.of(args[0]),audio=Path.of(args[1]),out=Path.of(args[2]);Files.createDirectories(out);System.setProperty("lab.testMode","true");System.setProperty("lab.startMuted","true");System.setProperty("lab.preloadInTest","true");System.setProperty("lab.warningSettingsTest","startup-"+UUID.randomUUID());
        long begin=System.nanoTime();Ui.initialize(root);AtomicReference<DetectionWindow> ref=new AtomicReference<>();
        try{
            SwingUtilities.invokeAndWait(()->{try{DetectionWindow w=new DetectionWindow(root);ref.set(w);set(w,"input",audio);set(w,"originalInput",audio);Method select=DetectionWindow.class.getDeclaredMethod("setPresetSelection",PresetAudio.Entry.class);select.setAccessible(true);select.invoke(w,PresetAudio.CUSTOM);w.setTitle("SemanticSirenLab [MUTED STARTUP BENCHMARK - NO MICROPHONE]");w.setVisible(true);}catch(Exception e){throw new RuntimeException(e);}});SwingUtilities.invokeAndWait(()->{});long visible=System.nanoTime();System.out.println(Json.stringify(Map.of("phase","ui_ready","internal_ui_ready_ms",ms(begin,visible))));System.out.flush();
            List<Map<String,Object>> runs=new ArrayList<>();List<Map<String,Object>> scoreRows=new ArrayList<>();
            for(int run=0;run<2;run++){
                long click=System.nanoTime();SwingUtilities.invokeAndWait(()->{try{Method start=DetectionWindow.class.getDeclaredMethod("start",boolean.class);start.setAccessible(true);start.invoke(ref.get(),false);}catch(Exception e){throw new RuntimeException(e);}});
                long ready=-1,warning=-1,until=System.nanoTime()+75_000_000_000L;WarningBackend.Score first=null;WarningBackend backend=null;DetectionEngine engine=(DetectionEngine)get(ref.get(),"engine");if(engine==null)throw new IllegalStateException("No file detection session");
                while(System.nanoTime()<until){
                    if(backend==null){backend=(WarningBackend)get(engine,"backend");if(backend!=null)ready=System.nanoTime();}
                    WarningBackend.Score current=(WarningBackend.Score)get(ref.get(),"latest");if(first==null&&current!=null)first=current;
                    if(warning<0&&((AtomicInteger)get(ref.get(),"modelCues")).get()>0)warning=System.nanoTime();
                    if(run==0&&ready>0&&System.nanoTime()-ready>=1_650_000_000L){SwingUtilities.invokeAndWait(()->{try{call(ref.get(),"stopDetection");}catch(Exception e){throw new RuntimeException(e);}});break;}
                    if(!engine.running())break;Thread.sleep(2);
                }
                if(engine.running())throw new IllegalStateException("Benchmark session timeout");SwingUtilities.invokeAndWait(()->{});Thread.sleep(120);SwingUtilities.invokeAndWait(()->{});
                if(backend==null||first==null)throw new IllegalStateException("No actual model score: "+((JLabel)get(ref.get(),"status")).getText());
                Map<String,Object> row=new LinkedHashMap<>();row.put("run",run);row.put("model_pid",backend.pid());row.put("start_to_backend_ready_observed_ms",ms(click,ready));row.put("first_audio_score_model_ms",first.modelMs());row.put("start_to_first_model_result_ms",ms(click,first.receivedNanos()));row.put("first_warning_request_observed_ms",warning<0?null:ms(click,warning));row.put("warning_poll_interval_ms",2);row.put("pid_alive_after_stop_120ms",ProcessHandle.of(backend.pid()).map(ProcessHandle::isAlive).orElse(false));
                runs.add(row);LiveMonitorView.Snapshot snap=((LiveMonitorView)get(ref.get(),"liveChart")).snapshot();for(var score:snap.scores())scoreRows.add(Map.of("run",run,"end_frame",score.end(),"siren",score.siren(),"horn",score.horn()));
                if(((WarningAudio)get(ref.get(),"audio")).cuePlayed()!=0||engine.microphone())throw new IllegalStateException("Physical audio not permitted");
            }
            Map<String,Object> result=new LinkedHashMap<>();result.put("backend",DetectorBackend.label());result.put("java_runtime",System.getProperty("java.runtime.version"));result.put("internal_ui_ready_ms",ms(begin,visible));result.put("runs",runs);result.put("natural_score_rows",scoreRows);result.put("scope","Actual Japanese-recording file run in App, first explicit stop then restart; software warning requests only, no acoustic response");result.put("physical_microphone_opened",false);result.put("physical_audio_opened",false);Files.writeString(out.resolve("result.json"),Json.pretty(result));System.out.println(Json.stringify(Map.of("phase","done","result",result)));System.out.flush();
        }finally{SwingUtilities.invokeAndWait(()->{if(ref.get()!=null)ref.get().dispatchEvent(new WindowEvent(ref.get(),WindowEvent.WINDOW_CLOSING));});}
    }
}
