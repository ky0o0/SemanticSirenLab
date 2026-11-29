package lab;

/** One frame/pixel mapping for both file charts. No independent scrolling clocks. */
final class HearingTimeAxis {
    static final int LEFT=55,RIGHT=20;
    static int end(int width){return Math.max(LEFT+1,width-RIGHT);}
    static int x(long frame,long frames,int width){return LEFT+(int)Math.round((end(width)-LEFT)*Math.max(0,Math.min(frames,frame))/(double)Math.max(1,frames));}
    static long frame(int x,long frames,int width){return Math.max(0,Math.min(frames,Math.round((x-LEFT)*(double)frames/(end(width)-LEFT))));}
}
