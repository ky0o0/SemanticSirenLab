package lab;
import java.io.*;
import java.nio.file.*;
import java.util.*;

/** Only validated numeric warning preferences. Never persists devices, files or armed state. */
final class WarningPreferences {
    record Values(WarningState.Config config,int musicVolume,int cueVolume){
        Values {Objects.requireNonNull(config);if(config.sirenThreshold()<.01||config.sirenThreshold()>.99||config.hornThreshold()<.01||config.hornThreshold()>.99)throw new IllegalArgumentException("Threshold outside UI domain");if(musicVolume<0||musicVolume>25||cueVolume<0||cueVolume>25)throw new IllegalArgumentException("Volume limit 0..25");}
    }
    record Loaded(Values values,boolean recovered,boolean migrated){}
    static Values defaults(){return new Values(new WarningState.Config(.20,.20,1,1.5,8,.5,2),10,10);}
    static Path location(Path root){
        if(!Boolean.getBoolean("lab.testMode"))return root.resolve(".runtime/warning-settings.json");
        String test=System.getProperty("lab.warningSettingsTest","");
        if(test.isEmpty())return null;
        if(!test.matches("[a-zA-Z0-9_-]{1,64}"))throw new IllegalArgumentException("Invalid test preference name");
        return root.resolve(".runtime/test-preferences/"+test+".json");
    }
    static Loaded load(Path file){
        if(file==null||!Files.exists(file))return new Loaded(defaults(),false,false);
        try{
            if(Files.isSymbolicLink(file)||Files.size(file)>8192)throw new IOException("Unexpected settings file");
            Object parsed=Json.parse(Files.readString(file));if(!(parsed instanceof Map<?,?> m))throw new IOException("Settings object");double version=number(m,"version");if(version!=1&&version!=2)throw new IOException("Settings version");
            double confirm=number(m,"confirm_windows");if(confirm!=Math.rint(confirm))throw new IOException("Integral confirmation count required");
            double st=number(m,"siren_threshold"),ht=number(m,"horn_threshold");
            // Match the supported UI domain; no silent clamping of research parameters.
            if(st<.01||st>.99||ht<.01||ht>.99)throw new IOException("Threshold outside UI domain");
            boolean migrated=version==1&&st==.35&&ht==.35&&confirm==2;
            var c=new WarningState.Config(migrated?.20:st,migrated?.20:ht,migrated?1:(int)confirm,number(m,"hold_seconds"),number(m,"cooldown_seconds"),number(m,"duck_ratio"),number(m,"restore_seconds"));
            return new Loaded(new Values(c,integer(m,"music_volume"),integer(m,"cue_volume")),false,migrated);
        }catch(IOException|RuntimeException e){return new Loaded(defaults(),true,false);}
    }
    private static double number(Map<?,?> m,String key)throws IOException{if(!(m.get(key) instanceof Number n)||!Double.isFinite(n.doubleValue()))throw new IOException("Invalid numeric field");return n.doubleValue();}
    private static int integer(Map<?,?> m,String key)throws IOException{double n=number(m,key);if(n<0||n>25||n!=Math.rint(n))throw new IOException("Invalid volume");return (int)n;}
    static void save(Path file,Values v)throws IOException{
        if(file==null)return;
        var c=v.config();Map<String,Object> m=new LinkedHashMap<>();
        m.put("version",2);m.put("siren_threshold",c.sirenThreshold());m.put("horn_threshold",c.hornThreshold());m.put("confirm_windows",c.confirmWindows());m.put("hold_seconds",c.holdSeconds());m.put("cooldown_seconds",c.cooldownSeconds());m.put("duck_ratio",c.duckRatio());m.put("restore_seconds",c.restoreSeconds());m.put("music_volume",v.musicVolume());m.put("cue_volume",v.cueVolume());
        Files.createDirectories(file.getParent());if(Files.isSymbolicLink(file))throw new IOException("Unexpected settings link");
        Path temporary=Files.createTempFile(file.getParent(),"warning-settings-",".partial");
        try{Files.writeString(temporary,Json.pretty(m));try{Files.move(temporary,file,StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);}catch(AtomicMoveNotSupportedException unsupported){Files.move(temporary,file,StandardCopyOption.REPLACE_EXISTING);}}finally{Files.deleteIfExists(temporary);}
    }
}
