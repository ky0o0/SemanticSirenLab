package lab;
import java.nio.file.*;
import java.util.*;

/** Selectable Live hop: 160ms windows are exact, chunk-independent, and equal the 480ms windows they share endpoints with. */
public final class LiveHopTest {
    private static void check(boolean value,String label){if(!value)throw new AssertionError(label);}
    private static List<WarningWindowBuffer.Window> collect(int hop,float[] input,int chunk){
        WarningWindowBuffer buffer=new WarningWindowBuffer(hop);List<WarningWindowBuffer.Window> out=new ArrayList<>();
        for(int at=0;at<input.length/2;at+=chunk){int n=Math.min(chunk,input.length/2-at);buffer.offer(input,at*2,n,at,out::add);}
        return out;
    }
    public static void main(String[] args)throws Exception{
        check(WarningWindowBuffer.SHORT_HOP==7056,"160ms at 44.1kHz is 7056 frames");
        check(WarningWindowBuffer.HOP==3*WarningWindowBuffer.SHORT_HOP,"480ms grid is a subset of the 160ms grid");
        check(new WarningWindowBuffer().hop()==WarningWindowBuffer.HOP,"Default stays 480ms");
        float[] input=new float[44100*4*2];Random random=new Random(141);for(int i=0;i<input.length;i++)input[i]=random.nextFloat()*.8f-.4f;
        var shortRef=collect(WarningWindowBuffer.SHORT_HOP,input,input.length/2);
        for(int chunk:new int[]{1,882,7057}){
            var actual=collect(WarningWindowBuffer.SHORT_HOP,input,chunk);check(actual.size()==shortRef.size(),"Count independent of chunk "+chunk);
            for(int i=0;i<actual.size();i++){check(actual.get(i).endFrame()==WarningWindowBuffer.WINDOW+(long)i*WarningWindowBuffer.SHORT_HOP,"Exact 160ms endpoint");check(Arrays.equals(actual.get(i).mono(),shortRef.get(i).mono()),"Same samples for chunk "+chunk);}
        }
        var longRef=collect(WarningWindowBuffer.HOP,input,882);
        check(shortRef.size()>=3*(longRef.size()-1)+1&&shortRef.size()<=3*longRef.size(),"About three times as many windows");
        for(int i=0;i<longRef.size();i++){var s=shortRef.get(3*i);check(s.endFrame()==longRef.get(i).endFrame()&&Arrays.equals(s.mono(),longRef.get(i).mono()),"Shared endpoints carry identical windows");}
        for(int bad:new int[]{0,-1,WarningWindowBuffer.WINDOW+1})try{new WarningWindowBuffer(bad);throw new AssertionError("Accepted hop "+bad);}catch(IllegalArgumentException expected){}
        DetectionEngine engine=new DetectionEngine(Path.of("."),null);
        try{engine.start(Path.of("x.wav"),null,false,1234);throw new AssertionError("Unsupported hop accepted");}catch(IllegalArgumentException expected){}
        check(!engine.running(),"Rejected hop does not start detection");
        System.out.println("PASS live hop: "+shortRef.size()+" windows at 160ms vs "+longRef.size()+" at 480ms, chunk-independent, shared endpoints identical");
    }
}
