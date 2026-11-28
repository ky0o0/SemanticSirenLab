package lab;
import java.util.*;
public final class DetectionWindowBufferTest {
    private static void check(boolean value,String label){if(!value)throw new AssertionError(label);}
    private static List<WarningWindowBuffer.Window> collect(float[] input,int[] chunks,long origin){
        WarningWindowBuffer buffer=new WarningWindowBuffer();List<WarningWindowBuffer.Window> results=new ArrayList<>();int at=0,index=0;
        while(at<input.length/2){int n=Math.min(chunks[index++%chunks.length],input.length/2-at);buffer.offer(input,at*2,n,origin+at,results::add);at+=n;}
        return results;
    }
    public static void main(String[] args){
        float[] input=new float[44100*3*2];Random random=new Random(77);for(int i=0;i<input.length;i++)input[i]=random.nextFloat()*.8f-.4f;
        long origin=100000;List<WarningWindowBuffer.Window> reference=collect(input,new int[]{input.length/2},origin);
        for(int[] chunks:new int[][]{{1},{882},{960},{107,441,8192,3}}){
            var actual=collect(input,chunks,origin);check(actual.size()==reference.size(),"Window count depends on chunk size");
            for(int i=0;i<actual.size();i++){var w=actual.get(i);check(w.endFrame()==origin+WarningWindowBuffer.WINDOW+(long)i*WarningWindowBuffer.HOP,"Exact sample endpoint");check(Arrays.equals(w.mono(),reference.get(i).mono()),"Chunk-dependent payload");int start=(int)(w.endFrame()-origin-WarningWindowBuffer.WINDOW);for(int n=0;n<w.mono().length;n++)check(w.mono()[n]==input[(start+n)*2]*.5f+input[(start+n)*2+1]*.5f,"Wrong stereo downmix/context");}
        }
        WarningWindowBuffer b=new WarningWindowBuffer();List<WarningWindowBuffer.Window> output=new ArrayList<>();b.offer(input,0,1000,0,output::add);
        try{b.offer(input,0,1000,1001,output::add);throw new AssertionError("Gap accepted");}catch(IllegalArgumentException expected){}
        try{b.offer(new float[]{Float.NaN,0},0,1,1000,output::add);throw new AssertionError("NaN accepted");}catch(IllegalArgumentException expected){}
        b.offer(input,2000,1000,1000,output::add);b.reset();b.offer(input,0,WarningWindowBuffer.WINDOW,500000,output::add);check(output.size()==1&&output.get(0).endFrame()==542998,"Fresh context after reset");
        System.out.println("PASS exact windows: single-frame/20ms/960-frame/mixed/large chunks, payloads, timestamps, gap/NaN rejection, echo reset");
    }
}
