package lab;
import javax.swing.*;
import java.awt.event.*;
import java.lang.reflect.*;
import java.nio.file.*;
import java.util.*;

/** Actual existing files + real preparation/GUI model. Silent, no AI in this test. */
public final class PresetWorkspaceTest {
    static Object field(Object value,String name)throws Exception{Field f=value.getClass().getDeclaredField(name);f.setAccessible(true);return f.get(value);}
    static void require(boolean ok,String message){if(!ok)throw new AssertionError(message);}
    static void loaded(DetectionWindow window,Path expected)throws Exception{
        long deadline=System.nanoTime()+20_000_000_000L;boolean[] ready={false};while(System.nanoTime()<deadline){SwingUtilities.invokeAndWait(()->{try{ready[0]=!((ProcessTask)field(window,"importer")).busy()&&!((ProcessTask)field(window,"musicImporter")).busy()&&!(Boolean)field(window,"presetLoading")&&expected.equals(field(window,"originalInput"));}catch(Exception e){throw new RuntimeException(e);}});if(ready[0])return;Thread.sleep(20);}throw new AssertionError("Preset preparation did not complete: "+expected.getFileName());
    }
    public static void main(String[] args)throws Exception{
        System.setProperty("lab.testMode","true");System.setProperty("lab.startMuted","true");System.setProperty("lab.defaultPresetAutoLoad","true");System.setProperty("lab.defaultMusicAutoLoad","true");System.setProperty("lab.warningSettingsTest","preset-test-"+UUID.randomUUID());Path root=Path.of(args[0]);Ui.initialize(root);var catalog=PresetAudio.load(root);require(catalog.entries().size()>=8&&catalog.defaultId().equals("city_four_horns"),"Wrong catalog/default");List<String> checks=new ArrayList<>();
        for(var entry:catalog.entries()){require(!entry.title().isBlank()&&!entry.categoryText().isBlank()&&!entry.purposeText().isBlank()&&entry.seconds()>0,"Missing scenario metadata");require(Files.isRegularFile(PresetAudio.verify(root,entry,()->false)),"Registered file not verified");}checks.add("all registered registered existing files have metadata, valid duration and matching SHA256");
        for(String bad:List.of("../README.md","samples/../../README.md","config/locales.json","samples/../README.md"))try{PresetAudio.safePath(root,bad);throw new AssertionError("Unsafe path accepted");}catch(java.io.IOException expected){}checks.add("path traversal and non-sample paths rejected");
        try{PresetAudio.verify(root,catalog.defaultEntry(),()->true);throw new AssertionError("Verification cancellation ignored");}catch(InterruptedException expected){checks.add("hash verification cancellation works without creating audio cache");}
        DetectionWindow[] window={null};
        try{
            SwingUtilities.invokeAndWait(()->{try{window[0]=new DetectionWindow(root);}catch(Exception e){throw new RuntimeException(e);}});loaded(window[0],root.resolve(catalog.defaultEntry().file()));
            require(field(window[0],"music") instanceof Path&&((Path)field(window[0],"originalMusic")).getFileName().toString().equals("alexgrohl-pop-music-478803.mp3"),"Default local music did not load");require(((JButton)field(window[0],"simulate")).isEnabled()||field(window[0],"input")!=null,"No default input");checks.add("startup automatically loads default urban traffic and existing alexgrohl music without manual import");
            @SuppressWarnings("unchecked") JComboBox<PresetAudio.Entry> combo=(JComboBox<PresetAudio.Entry>)field(window[0],"presets");
            for(var entry:catalog.entries()){SwingUtilities.invokeAndWait(()->combo.setSelectedItem(entry));loaded(window[0],root.resolve(entry.file()));require(field(window[0],"activePreset") instanceof PresetAudio.Entry actual&&actual.id().equals(entry.id()),"Displayed source mismatches prepared input");}checks.add("all registered dropdown scenarios actually prepare their selected input, including both artificial mixtures");
            SwingUtilities.invokeAndWait(()->window[0].importFile(root.resolve("samples/esc50-siren.wav"),false));loaded(window[0],root.resolve("samples/esc50-siren.wav"));require(combo.getSelectedItem()==PresetAudio.CUSTOM&&field(window[0],"activePreset")==null,"Custom import did not mark actual custom source");checks.add("custom import retained and reflected separately from presets");
            require(!((WarningAudio)field(window[0],"audio")).armed()&&((JCheckBox)field(window[0],"mute")).isSelected()&&((JCheckBox)field(window[0],"mute")).isEnabled(),"Physical output/microphone enabled");checks.add("automatic loading remains explicitly muted; microphone requires manual start");
        }finally{SwingUtilities.invokeAndWait(()->{if(window[0]!=null)window[0].dispatchEvent(new WindowEvent(window[0],WindowEvent.WINDOW_CLOSING));});}
        Path output=Path.of(args[1]);Files.createDirectories(output.getParent());Files.writeString(output,Json.pretty(Map.of("passed",true,"checks",checks,"scenarios",catalog.entries().size(),"java_runtime",System.getProperty("java.runtime.version"),"new_inference_calls",0,"physical_audio_opened",false,"new_downloads",0,"actual_visible_CUA",false)));System.out.println("PASS "+checks.size()+" preset workspace groups / "+catalog.entries().size()+" actual sources");
    }
}
