package lab;
import java.nio.file.Path;

/** No real microphones, output lines, model calls or inferred human outcomes. */
public final class WarningPolicyTest {
    static int checks;
    static void check(boolean value,String what){
        if(!value)throw new AssertionError(what);
        checks++;
    }
    public static void main(String[] args){
        var state=new WarningState(new WarningState.Config(.2,.2,2,1.5,8,.5,2));
        check(!state.observe(.2,0,0).active(),"first candidate");
        check(!state.observe(0,.2,480).active(),"alternation cannot confirm");
        state.discontinuity();
        check(!state.observe(0,.2,960).active(),"gap clears evidence");
        check(state.observe(0,.2,1440).cue(),"horn confirmed");
        check(!state.observe(.3,.4,1920).cue(),"siren needs confirmation");
        var second=state.observe(.3,.4,2400);
        check(second.active()&&second.cue()&&!second.changed(),"new family under continuous ducking");
        check(!state.observe(.5,.5,12000).cue(),"no timer-only replay");
        state.reset();
        check(!state.observe(.4,.4,0).cue()&&state.observe(.4,.4,480).cue(),"coalesced confirmation");
        check(!state.observe(.5,.5,960).cue(),"both latches consumed");
        state.observe(0,.5,1440);
        state.discontinuity();
        state.observe(0,.5,3400);
        check(!state.observe(.5,.5,9600).cue()&&!state.observe(.5,.5,10080).cue(),"gap is not low evidence");
        state.observe(0,.5,10560);
        check(state.observe(0,.5,12100).active(),"horn alone keeps ducking");
        state.observe(.5,.5,12580);
        check(state.observe(.5,.5,13060).cue(),"siren can rearm independently");
        check(DetectionWindow.expiredResult(240_000_000,241),"combined deadline");
        check(!DetectionWindow.expiredResult(240_000_000,240),"exact deadline");
        check(DetectionWindow.expiredResult(-1,0)&&DetectionWindow.expiredResult(0,Double.NaN),"bad timing");
        var engine=new DetectionEngine(Path.of("."),null);
        engine.accountCapture(false,123);
        check(engine.rebuildFrames()==0,"startup separate");
        engine.accountCapture(true,882);
        engine.accountCapture(false,1000);
        engine.accountCapture(true,882);
        engine.accountCapture(false,50000);
        check(engine.maskedFrames()==1764&&engine.rebuildFrames()==1000+WarningBackend.WINDOW,
            "repeated masks count partial warmups exactly");
        try(var audio=new WarningAudio(()->{throw new AssertionError("muted line opened");})){
            audio.armed(true);
            audio.volumes(.1,0);
            Runnable fail=()->{throw new AssertionError("silent cue started an echo gap");};
            audio.cue(WarningAudio.builtinCue(),fail,fail);
            check(audio.armed()&&!audio.cueAudibleRequested(),"music may remain armed without a cue");
            check(audio.cueRequests()==1&&audio.cuePlayed()==0,"requested is not played");
            audio.volumes(.1,.1);
            check(audio.cueAudibleRequested(),"positive gain eligible again");
        }
        System.out.println("PASS "+checks+" deterministic policy checks");
    }
}
