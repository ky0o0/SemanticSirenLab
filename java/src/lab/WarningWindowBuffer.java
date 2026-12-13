package lab;
import java.util.function.Consumer;

/** Exact-sample detector windows, independent of capture/read chunk boundaries. */
final class WarningWindowBuffer {
    static final int WINDOW=42998,HOP=21168,SHORT_HOP=7056;
    record Window(long endFrame,float[] mono){}
    private final float[] ring=new float[WINDOW];private final int hop;
    WarningWindowBuffer(){this(HOP);}
    WarningWindowBuffer(int hop){if(hop<1||hop>WINDOW)throw new IllegalArgumentException("Hop must be 1..WINDOW frames");this.hop=hop;}
    int hop(){return hop;}
    private int write;
    private long seen,nextEnd=WINDOW,nextInput=-1;

    void reset(){write=0;seen=0;nextEnd=WINDOW;nextInput=-1;}
    long nextInput(){return nextInput<0?0:nextInput;}

    void offer(float[] stereo,int offset,int frames,long inputStart,Consumer<Window> sink){
        if(offset<0||frames<0||inputStart<0||(long)offset+frames*2L>stereo.length)throw new IllegalArgumentException("Invalid stereo frame range");
        long end=Math.addExact(inputStart,frames);
        if(frames==0)return;
        if(nextInput>=0&&inputStart!=nextInput)throw new IllegalArgumentException("Detector input discontinuity: reset context before a gap or overlap");
        // Reject malformed blocks before mutating context.
        for(int i=offset;i<offset+frames*2;i++)if(!Float.isFinite(stereo[i]))throw new IllegalArgumentException("Nonfinite detector input");
        int consumed=0;
        while(consumed<frames){
            int take=(int)Math.min(frames-consumed,nextEnd-seen);
            for(int i=0;i<take;i++){
                int at=offset+(consumed+i)*2;
                ring[write]=stereo[at]*.5f+stereo[at+1]*.5f;
                write=(write+1)%WINDOW;
            }
            consumed+=take;seen+=take;
            if(seen==nextEnd){
                float[] mono=new float[WINDOW];int tail=WINDOW-write;
                System.arraycopy(ring,write,mono,0,tail);System.arraycopy(ring,0,mono,tail,write);
                sink.accept(new Window(inputStart+consumed,mono));nextEnd+=hop;
            }
        }
        nextInput=end;
    }
}
