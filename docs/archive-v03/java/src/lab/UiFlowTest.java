package lab;
import javax.swing.*;
import java.awt.*;
import java.awt.event.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.atomic.*;
/** Actual Swing actions launch real Python file tasks; playback/microphone are never clicked. */
final class UiFlowTest {
    static void run(Path root)throws Exception{
        System.setProperty("lab.testMode","true");AtomicReference<Main> reference=new AtomicReference<>();
        SwingUtilities.invokeAndWait(()->{Main app=new Main(root);app.addNotify();reference.set(app);});Main app=reference.get();
        try{
            TestPanel test=find(app.getContentPane(),TestPanel.class);ExperimentPanel experiment=find(app.getContentPane(),ExperimentPanel.class);
            Set<Path> old=directories(root.resolve("experiments/tests"));
            SwingUtilities.invokeAndWait(()->test.importAudio(root.resolve("samples/esc50-siren.wav")));await(()->!test.busy(),30000,"File import");flush();
            SwingUtilities.invokeAndWait(()->{TargetControls controls=find(test,TargetControls.class);controls.siren.setSelected(false);controls.horn.setSelected(true);controls.bell.setSelected(true);controls.strategy.setSelectedIndex(1);controls.profile.setSelectedIndex(2);button(test,Ui.t("test.run")).doClick();});
            await(()->!test.busy(),90000,"File multi-target extraction/classification");flush();Path extraction=newDirectory(root.resolve("experiments/tests"),old);Map<?,?> first=summary(extraction);
            SelfTest.check(first.get("targets")instanceof java.util.List<?> list&&list.equals(java.util.List.of("car_horn")),"UI ignored selected horn target");SelfTest.check(first.get("classification")instanceof Map,"UI did not run selected classifier");SelfTest.check(Files.isRegularFile(extraction.resolve("car_horn.wav")),"Real independent stem missing");SelfTest.check(button(test,Ui.t("save.audio")).isEnabled(),"Successful extraction save unavailable");
            old=directories(root.resolve("experiments/tests"));
            SwingUtilities.invokeAndWait(()->{TargetControls c=find(test,TargetControls.class);c.horn.setSelected(false);button(test,Ui.t("test.run")).doClick();});await(()->!test.busy(),90000,"Bell-only Test");flush();Path bellOnly=newDirectory(root.resolve("experiments/tests"),old);SelfTest.check(Boolean.FALSE.equals(summary(bellOnly).get("has_extraction_output")),"Bell-only pretended extraction");SelfTest.check(!Files.exists(bellOnly.resolve("output.wav"))&&!button(test,Ui.t("save.audio")).isEnabled()&&!button(test,Ui.t("play.result")).isEnabled(),"Bell-only exposed separated audio");
            Set<Path> previous=directories(root.resolve("experiments/configured"));
            SwingUtilities.invokeAndWait(()->{JTextArea editor=editor(experiment);Map<String,Object> c=new LinkedHashMap<>();c.put("schema_version",1);c.put("mode","file");c.put("input_file","samples/esc50-rain.wav");c.put("targets",java.util.List.of());c.put("bell",true);c.put("profile","balanced");c.put("start_seconds",0);c.put("end_seconds",1.25);c.put("seed",67);editor.setText(Json.pretty(c));button(experiment,Ui.t("experiment.run")).doClick();});
            await(()->!experiment.busy(),90000,"Experiment JSON file task");flush();Path batch=newDirectory(root.resolve("experiments/configured"),previous);SelfTest.check(Boolean.TRUE.equals(summaryFile(batch.resolve("suite-status.json")).get("complete")),"Experiment task failed");SelfTest.check(Files.isRegularFile(batch.resolve("repeat-01/predictions.csv"))&&!Files.exists(batch.resolve("repeat-01/output.wav")),"Experiment classification-only contract");
            Path record=root.resolve("research/ui-file-flow.json");Files.writeString(record,Json.pretty(Map.of("passed",true,"test_extraction",root.relativize(extraction).toString(),"test_bell_only",root.relativize(bellOnly).toString(),"experiment",root.relativize(batch).toString(),"physical_audio_opened",false,"sound_played",false,"java_version",System.getProperty("java.version"))));
            System.out.println("Actual UI file import / selected horn stem / real YAMNet / bell-only disabled export / Experiment JSON execution PASS");
        }finally{SwingUtilities.invokeAndWait(()->app.dispatchEvent(new WindowEvent(app,WindowEvent.WINDOW_CLOSING)));}
    }
    private static void flush()throws Exception{SwingUtilities.invokeAndWait(()->{});}
    private static void await(java.util.function.BooleanSupplier done,long ms,String name)throws Exception{long until=System.nanoTime()+ms*1_000_000;while(!done.getAsBoolean()&&System.nanoTime()<until)Thread.sleep(30);SelfTest.check(done.getAsBoolean(),name+" timed out");}
    private static Set<Path> directories(Path root)throws Exception{if(!Files.isDirectory(root))return Set.of();try(var paths=Files.list(root)){return new HashSet<>(paths.filter(Files::isDirectory).toList());}}
    private static Path newDirectory(Path root,Set<Path> before)throws Exception{Set<Path> now=directories(root);now.removeAll(before);SelfTest.check(now.size()==1,"Expected one newly saved run");return now.iterator().next();}
    private static Map<?,?> summary(Path folder)throws Exception{return summaryFile(folder.resolve("summary.json"));}
    private static Map<?,?> summaryFile(Path f)throws Exception{return (Map<?,?>)Json.parse(Files.readString(f));}
    private static JButton button(Container parent,String text){for(Component c:parent.getComponents()){if(c instanceof JButton b&&b.getText().equals(text))return b;if(c instanceof Container child){JButton b=button(child,text);if(b!=null)return b;}}return null;}
    private static <T> T find(Container parent,Class<T> type){if(type.isInstance(parent))return type.cast(parent);for(Component c:parent.getComponents())if(c instanceof Container child){T found=find(child,type);if(found!=null)return found;}return null;}
    private static JTextArea editor(Container parent){for(Component c:parent.getComponents()){if(c instanceof JTextArea a)try{if(Json.parse(a.getText())instanceof Map<?,?> m&&m.containsKey("schema_version"))return a;}catch(Exception ignored){}if(c instanceof Container child){JTextArea a=editor(child);if(a!=null)return a;}}return null;}
}
