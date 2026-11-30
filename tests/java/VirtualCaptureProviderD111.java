package lab;

import javax.sound.sampled.*;
import javax.sound.sampled.spi.MixerProvider;
import java.lang.reflect.*;

/** Test-classpath-only SPI. Generates PCM; never delegates to any real mixer. */
public final class VirtualCaptureProviderD111 extends MixerProvider {
    public static final Mixer.Info INFO=new Info();
    static volatile CaptureEngineStudyD111.Scenario selected;
    private static final class Info extends Mixer.Info {Info(){super("SemanticSirenLab Virtual Capture D111","Digital research fixture","Generated PCM only; no physical device","1");}}
    @Override public Mixer.Info[] getMixerInfo(){return new Mixer.Info[]{INFO};}
    @Override public Mixer getMixer(Mixer.Info requested){
        if(requested!=INFO)throw new IllegalArgumentException("Not the virtual D111 mixer");
        CaptureEngineStudyD111.Scenario scenario=selected;
        if(scenario==null)throw new IllegalStateException("Virtual capture scenario not selected");
        return (Mixer)Proxy.newProxyInstance(getClass().getClassLoader(),new Class<?>[]{Mixer.class},(proxy,method,args)->{
            return switch(method.getName()){
                case "getMixerInfo" -> INFO;
                case "getLineInfo" -> new Line.Info(Mixer.class);
                case "isLineSupported" -> supports(scenario,args[0]);
                case "getLine" -> {if(!supports(scenario,args[0]))throw new LineUnavailableException("Only the selected generated PCM format is supported");yield scenario.line;}
                case "getTargetLineInfo" -> new Line.Info[]{new DataLine.Info(TargetDataLine.class,scenario.format)};
                case "getSourceLineInfo","getSourceLines" -> method.getName().equals("getSourceLines")?new Line[0]:new Line.Info[0];
                case "getTargetLines" -> scenario.open?new Line[]{scenario.line}:new Line[0];
                case "getMaxLines" -> 1;
                case "isOpen" -> true;
                case "isSynchronizationSupported","isControlSupported" -> false;
                case "getControls" -> new Control[0];
                case "getControl" -> throw new IllegalArgumentException("No physical controls");
                case "open","close","addLineListener","removeLineListener","synchronize","unsynchronize" -> null;
                case "toString" -> "Generated virtual D111 mixer";
                case "hashCode" -> System.identityHashCode(proxy);
                case "equals" -> proxy==args[0];
                default -> throw new AssertionError("Unexpected virtual mixer method: "+method);
            };
        });
    }
    private static boolean supports(CaptureEngineStudyD111.Scenario s,Object requested){
        if(!(requested instanceof DataLine.Info info)||!TargetDataLine.class.isAssignableFrom(info.getLineClass()))return false;
        for(AudioFormat format:info.getFormats())if(format.getSampleRate()==s.format.getSampleRate()&&format.getChannels()==s.format.getChannels()
                &&format.getSampleSizeInBits()==16&&format.getEncoding().equals(AudioFormat.Encoding.PCM_SIGNED)&&!format.isBigEndian())return true;
        return false;
    }
}
