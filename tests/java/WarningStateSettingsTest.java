package lab;
import java.util.*;
/** Parameter changes must not reuse evidence collected under another threshold. */
public final class WarningStateSettingsTest {
    public static void main(String[] args){
        var base=new WarningState.Config(.35,.35,2,1.5,8,.5,2);var strict=new WarningState.Config(.8,.8,2,1.5,8,.6,2);var state=new WarningState(base);int checks=0;
        require(!state.observe(.4,0,0).active());checks++;
        state.configure(strict,100);require(!state.observe(.9,0,480).active());checks++;
        require(state.observe(.9,0,960).cue());checks++;
        state.observe(0,0,1200);state.configure(base,2000);require(state.observe(0,0,2800).active());checks++;
        require(state.observe(0,0,4200).active());checks++;
        require(!state.observe(0,0,4320).active());checks++;
        state.configure(base,4400);require(!state.observe(.9,0,4500).active());checks++;
        var decision=state.observe(.9,0,4980);require(decision.active()&&!decision.cue());checks++;
        require(Math.abs(state.factor(5130)-.5)<1e-9);checks++;
        state.end(5200);require(state.factor(7200)==1);checks++;
        System.out.println(Json.pretty(Map.of("passed",true,"checks",checks,"scope","deterministic parameter-change state regression; no model/physical audio")));
    }
    static void require(boolean condition){if(!condition)throw new AssertionError("Parameter change state transition");}
}
