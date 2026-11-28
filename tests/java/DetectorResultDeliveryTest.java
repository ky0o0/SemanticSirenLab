package lab;
import java.nio.file.*;
import java.util.*;
/** Actual CPU model, deliberately delayed result consumer. Never opens audio devices. */
public final class DetectorResultDeliveryTest {
    public static void main(String[] args)throws Exception{
        Path root=Path.of(args[0]);List<Long> ends=new ArrayList<>();
        try(WarningBackend backend=new WarningBackend(root,()->false,true)){
            float[] first=new float[WarningBackend.WINDOW*2],hop=new float[WarningBackend.HOP*2];
            backend.offer(first,0,WarningBackend.WINDOW,0);
            waitFor(backend,1);
            backend.offer(hop,0,WarningBackend.HOP,WarningBackend.WINDOW);
            waitFor(backend,2);
            backend.offer(hop,0,WarningBackend.HOP,WarningBackend.WINDOW+WarningBackend.HOP);
            waitFor(backend,3);
            // The old latest-only engine can observe only the last of these three completions.
            WarningBackend.Score value;while((value=backend.pollResult())!=null)ends.add(value.inputEndFrame());
            if(!ends.equals(List.of((long)WarningBackend.WINDOW,(long)WarningBackend.WINDOW+WarningBackend.HOP,(long)WarningBackend.WINDOW+2*WarningBackend.HOP))||backend.skipped()!=0)throw new AssertionError("Completed evidence lost or reordered: "+ends);
        }
        WarningState state=new WarningState(new WarningState.Config(.35,.35,2,1.5,8,.5,2));
        if(state.observe(.9,0,0).active())throw new AssertionError();state.discontinuity();
        if(state.observe(.9,0,1000).active())throw new AssertionError("Missing context counted as consecutive positive evidence");
        if(!state.observe(.9,0,1480).active())throw new AssertionError("Adjacent positives did not confirm");
        state.observe(0,0,2000);state.discontinuity();
        if(!state.observe(0,0,5000).active())throw new AssertionError("Missing contexts counted as observed low duration");
        System.out.println(Json.pretty(Map.of("passed",true,"backend",DetectorBackend.label(),"retained_actual_results",ends,"gap_resets_confirmation_and_release_evidence",true,"physical_audio_opened",false,"scope","Digital silence tests delivery, not real negative-recording accuracy")));
    }
    private static void waitFor(WarningBackend b,long count)throws Exception{long until=System.nanoTime()+5_000_000_000L;while(b.completed()<count&&System.nanoTime()<until){if(b.error()!=null)throw new AssertionError(b.error());Thread.sleep(10);}if(b.completed()!=count)throw new AssertionError("Actual model result timeout");}
}
