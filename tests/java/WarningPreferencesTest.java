package lab;
import java.nio.file.*;
import java.util.*;
/** Persistence failures cannot arm output or inject private paths into stored settings. */
public final class WarningPreferencesTest {
    public static void main(String[] args)throws Exception{
        Path directory=Files.createTempDirectory("warning-preferences-test-");Path file=directory.resolve("settings.json");int checks=0;
        try{
            check(!WarningPreferences.load(file).recovered()&&WarningPreferences.load(file).values().config().equals(new WarningState.Config(.20,.20,1,1.5,8,.5,2)),"missing uses requested0.20/1defaults");checks++;
            var values=new WarningPreferences.Values(new WarningState.Config(.42,.61,3,2.1,9,.65,3.2),8,4);
            WarningPreferences.save(file,values);check(WarningPreferences.load(file).values().equals(values),"round trip");checks++;
            @SuppressWarnings("unchecked") Map<String,Object> data=(Map<String,Object>)Json.parse(Files.readString(file));
            check(data.size()==10&&!data.containsKey("armed")&&!data.containsKey("file"),"allowlist schema");checks++;
            for(String invalid:List.of("{","[]","{\"version\":2}",Files.readString(file).replace("0.42","0.001"),Files.readString(file).replace("\"confirm_windows\": 3","\"confirm_windows\": 2.5")," ".repeat(8193))){Files.writeString(file,invalid);check(WarningPreferences.load(file).recovered(),"invalid settings fallback");checks++;}
            WarningPreferences.save(file,values);data.put("version",1);data.put("siren_threshold",.35);data.put("horn_threshold",.35);data.put("confirm_windows",2);Files.writeString(file,Json.pretty(data));var migrated=WarningPreferences.load(file);check(migrated.migrated()&&!migrated.recovered()&&migrated.values().config().sirenThreshold()==.20&&migrated.values().config().hornThreshold()==.20&&migrated.values().config().confirmWindows()==1&&migrated.values().musicVolume()==8,"recognized legacy defaults migrate, volume preserved");checks++;
            WarningPreferences.save(file,migrated.values());check(!WarningPreferences.load(file).migrated(),"migration is one-time with schema2");checks++;
            data.put("siren_threshold",.42);data.put("horn_threshold",.61);data.put("confirm_windows",3);Files.writeString(file,Json.pretty(data));check(WarningPreferences.load(file).values().equals(values)&&!WarningPreferences.load(file).migrated(),"legacy custom settings preserved");checks++;
            WarningPreferences.save(file,values);data.put("armed",true);data.put("microphone",true);data.put("private_path","must not persist");Files.writeString(file,Json.pretty(data));var loaded=WarningPreferences.load(file);check(loaded.values().equals(values),"unknown fields have no authority");checks++;
            WarningPreferences.save(file,loaded.values());check(!Files.readString(file).contains("private_path")&&!Files.readString(file).contains("armed"),"save strips unknown fields");checks++;
            System.setProperty("lab.testMode","true");check(WarningPreferences.location(directory)==null,"tests isolated by default");checks++;
            System.setProperty("lab.warningSettingsTest","safe-test");check(WarningPreferences.location(directory).startsWith(directory.resolve(".runtime/test-preferences")),"explicit isolated GUI test location");checks++;
            System.out.println(Json.pretty(Map.of("passed",true,"checks",checks,"physical_microphone_opened",false,"physical_output_opened",false)));
        }finally{System.clearProperty("lab.warningSettingsTest");Files.deleteIfExists(file);Files.deleteIfExists(directory);}
    }
    static void check(boolean value,String label){if(!value)throw new AssertionError(label);}
}
