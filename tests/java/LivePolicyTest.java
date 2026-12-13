package lab;
import java.nio.file.*;
import java.lang.reflect.*;
import java.util.*;
/** Synthetic timing / cooldown / echo-state checks only, never hardware or accuracy. */
public final class LivePolicyTest {
    static void check(boolean ok,String why){if(!ok)throw new AssertionError(why);}
    static WarningState.Config cfg(double horn,int confirm){return new WarningState.Config(.2,horn,confirm,1.5,8,.5,2);}
    static void set(Object o,String name,Object v)throws Exception{Field f=o.getClass().getDeclaredField(name);f.setAccessible(true);f.set(o,v);}
    public static void main(String[] args)throws Exception{
        List<String> groups=new ArrayList<>();var low=new WarningState(cfg(.1,1));var normal=new WarningState(cfg(.2,1));check(low.observe(0,.15,1000).cue()&&!normal.observe(0,.15,1000).active(),"0.10/0.20 not distinguishable");groups.add("0.15 horn synthetic evidence activates0.10 only");
        int cues=1;for(long t=1480;t<=12000;t+=480)if(low.observe(0,.3,t).cue())cues++;check(cues==1,"Continuous score retriggers after cooldown");groups.add("continuous warning never repeats cue solely because cooldown expires");
        var s=new WarningState(cfg(.2,1));check(s.observe(0,.3,1000).cue(),"First cue");s.observe(0,0,1480);check(!s.observe(0,0,3400).active(),"Release missing");var d=s.observe(.8,0,3880);check(d.active()&&d.cue(),"Horn cooldown masked a fresh siren");
        check(Math.abs(s.factor(4030)-.5)<1e-12,"New siren disabled ducking");
        groups.add("new siren inside horn cooldown cues and ducks independently");
        s.observe(0,0,4360);s.observe(0,0,6280);
        check(!s.observe(.8,0,9160).cue(),"Siren replayed inside its own cooldown");
        check(s.observe(0,.3,9640).cue(),"Horn outside its own cooldown not cued");
        s.observe(0,0,10120);s.observe(0,0,11650);
        check(s.observe(.8,0,11880).cue(),"Siren not rearmed at exact 8-second boundary");
        groups.add("each family honors its own eight-second cooldown and exact boundary");
        s=new WarningState(cfg(.2,2));check(!s.observe(0,.3,1000).active(),"Confirm2 activates early");s.discontinuity();check(!s.observe(0,.3,1960).active(),"Gap reused old evidence");check(s.observe(0,.3,2440).cue(),"Fresh consecutive evidence lost");s.observe(0,0,2920);s.discontinuity();check(s.observe(0,0,4840).active(),"Missing context falsely counted as quiet hold");groups.add("context gaps break confirmation and do not fabricate quiet duration");
        DetectionEngine engine=new DetectionEngine(Path.of(args[0]),new DetectionEngine.Listener(){public void score(WarningBackend.Score score,double seconds){}public void status(String text){}public void finished(String text){}});
        check(!engine.echoSuppressed(),"File mode echo gate");set(engine,"microphone",true);engine.cueStarted();check(engine.echoSuppressed(),"Cue start not gated");long before=System.nanoTime();engine.cueEnded();check(engine.echoSuppressed(),"Cue tail not gated");Field f=DetectionEngine.class.getDeclaredField("suppressedUntil");f.setAccessible(true);long deadline=(Long)f.get(engine);check(deadline>=before+350_000_000L,"Echo tail shortened");set(engine,"suppressedUntil",System.nanoTime()-1);check(!engine.echoSuppressed(),"Gate never releases");engine.close();groups.add("microphone cue/tail gate state visible;350ms tail; no capture/backend created");
        WarningWindowBuffer b=new WarningWindowBuffer();List<WarningWindowBuffer.Window> windows=new ArrayList<>();float[] input=new float[WarningWindowBuffer.WINDOW*2];b.offer(input,0,10000,0,windows::add);b.reset();b.offer(input,0,WarningWindowBuffer.WINDOW-1,100000,windows::add);check(windows.isEmpty(),"Old cue context leaked after reset");b.offer(input,0,1,100000+WarningWindowBuffer.WINDOW-1,windows::add);check(windows.size()==1&&windows.get(0).endFrame()==100000+WarningWindowBuffer.WINDOW,"Fresh exact window wrong");groups.add("after reset no score before42998 fresh frames: about975ms blind-context budget");
        Path out=Path.of(args[1]);Files.createDirectories(out.getParent());Files.writeString(out,Json.pretty(Map.of("passed",true,"groups",groups,"java_runtime",System.getProperty("java.runtime.version"),"physical_audio_opened",false,"physical_microphone_opened",false,"new_AI_calls",0,"scope","Synthetic policy/echo status/window invariants, not acoustic echo cancellation or real event timing")));System.out.println("PASS "+groups.size()+" cooldown / echo / threshold groups");
    }
}
