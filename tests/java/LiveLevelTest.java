package lab;
import javax.swing.*;
import java.nio.file.*;
import java.util.*;

/** dBFS formula and bounded shared graph model; synthetic numerical fixtures only. */
public final class LiveLevelTest {
    static void check(boolean ok,String why){if(!ok)throw new AssertionError(why);}
    static void near(double a,double b){check(Math.abs(a-b)<1e-8,"Level mismatch: "+a+" vs "+b);}
    public static void main(String[] args)throws Exception{
        System.setProperty("lab.testMode","true");Ui.initialize(Path.of(args[0]));List<String> checks=new ArrayList<>();
        var z=InputLevel.measure(new float[20],10,10,false);check(z.rmsDbfs()==Double.NEGATIVE_INFINITY&&z.peakDbfs()==Double.NEGATIVE_INFINITY,"Silence invented finite dB");checks.add("digital zero is negative infinity, not a measured floor");
        float[] values=new float[882*2];Arrays.fill(values,.5f);var half=InputLevel.measure(values,882,1764,true);near(half.rmsDbfs(),20*Math.log10(.5));near(half.peakDbfs(),20*Math.log10(.5));check(half.startFrame()==882&&half.endFrame()==1764&&half.echoSuppressed(),"Frame / gate flags wrong");checks.add("half-scale RMS/peak -6.0206dBFS and exact input frame identity");
        Arrays.fill(values,1);near(InputLevel.measure(values,882,882,false).rmsDbfs(),0);checks.add("full-scale DC has0dBFS");
        for(int i=0;i<882;i++){values[i*2]=.5f;values[i*2+1]=-.5f;}near(InputLevel.measure(values,882,882,false).rmsDbfs(),20*Math.log10(.5));checks.add("opposite stereo phases retain channel power, no false cancellation");
        var partial=InputLevel.measure(new float[]{.5f,.5f,Float.NaN,Float.NaN},1,1,false);near(partial.rmsDbfs(),20*Math.log10(.5));checks.add("partial final block excludes unused buffer suffix");
        try{InputLevel.measure(new float[]{Float.NaN,0},1,1,false);throw new AssertionError("NaN accepted");}catch(IllegalArgumentException expected){}try{InputLevel.measure(values,0,0,false);throw new AssertionError("Empty accepted");}catch(IllegalArgumentException expected){}checks.add("invalid frames/nonfinite valid samples rejected");
        SwingUtilities.invokeAndWait(()->{
            LiveMonitorView view=new LiveMonitorView();for(int i=0;i<10000;i++){view.level(new InputLevel.Sample(i*882L,(i+1)*882L,-20,-10,i%20==0));if(i%24==0)view.add(.1,.3,(i+1)*882L,true,false);}view.thresholds(.2,.1);var s=view.snapshot();check(s.levels().size()<=3100&&s.scores().size()<=160,"History unbounded");check(s.right()==8820000&&s.right()-s.left()==44100*30,"Shared moving input timeline wrong");near(s.hornThreshold(),.1);view.clear();check(view.snapshot().levels().isEmpty()&&view.snapshot().scores().isEmpty(),"New run reused history");
            view.level(new InputLevel.Sample(0,44100,-10,-3,false));view.add(.4,.1,42998,true,true);view.add(.4,.1,64166,true,false);view.thresholds(.2,.2);check(view.snapshot().right()==44100*5,"Initial timeline wrong");
            check(view.snapshot().scores().size()==1&&view.snapshot().scores().get(0).end()==42998,"Artificial EOF context plotted beyond natural input");
            view.begin(42);view.level(new InputLevel.Sample(100000,100882,-10,-3,false),41);view.thresholds(.2,.2);check(view.snapshot().levels().isEmpty(),"Prior-run callback contaminated new timeline");view.level(new InputLevel.Sample(0,882,-20,-10,false),42);view.thresholds(.2,.2);check(view.snapshot().levels().size()==1,"Current-run input rejected");
            for(String language:List.of("zh","ja","en")){Ui.language=language;for(String key:List.of("live.level.title","live.level.note","live.level.no.score","live.level.follow","live.level.all","d.hop","d.hop.note"))check(!Ui.t(key).equals(key),"Locale missing");}
        });checks.add("default 30second follow window on a shared axis, threshold changes and reset; 30 min history and Show all are covered by LiveChartZoomTest and LiveHopChartTest");checks.add("all live level controls and limits localized in3languages");
        Path out=Path.of(args[1]);Files.createDirectories(out.getParent());Files.writeString(out,Json.pretty(Map.of("passed",true,"checks",checks,"java_runtime",System.getProperty("java.runtime.version"),"physical_microphone_opened",false,"physical_audio_opened",false,"new_AI_calls",0,"scope","Synthetic level formulas / chart model, not physical SPL")));System.out.println("PASS "+checks.size()+" input-level / shared-axis groups");
    }
}
