package lab;
import java.nio.file.*;
/** Real licensed recorded-source integration; no microphone or playback. */
public final class HearingRenderFixture {
    public static void main(String[] args)throws Exception{
        System.setProperty("lab.testMode","true");Path root=Path.of(args[0]);Ui.initialize(root);Path env=root.resolve(".runtime/n80-fixture/environment.wav"),music=root.resolve(".runtime/n80-fixture/music.wav");
        var result=SimulationRender.run(root,env,music,new WarningState.Config(.35,.35,2,1.5,8,.5,2),WarningAudio.builtinCue(),.1,.1,()->false,text->{});
        var bundle=HearingRun.calculate(root,result,env,music,new HearingRun.Levels(75,65,65),()->false,System.out::println);
        System.out.println("PASS realAI / five modes / "+result.windows()+" windows / "+result.cues()+" cues / "+bundle.directory().getFileName());
    }
}
