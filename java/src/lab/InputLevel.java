package lab;

/** Uncalibrated digital input level, referenced to normalized PCM full scale. */
final class InputLevel {
    record Sample(long startFrame,long endFrame,double rmsDbfs,double peakDbfs,boolean echoSuppressed){}
    static Sample measure(float[] stereo,int frames,long endFrame,boolean suppressed){
        if(frames<=0||frames>stereo.length/2||endFrame<frames)throw new IllegalArgumentException("Invalid level frame range");
        double sum=0,peak=0;
        for(int i=0;i<frames*2;i++){
            double x=stereo[i];if(!Double.isFinite(x))throw new IllegalArgumentException("Nonfinite input level");
            sum+=x*x;peak=Math.max(peak,Math.abs(x));
        }
        return new Sample(endFrame-frames,endFrame,sum==0?Double.NEGATIVE_INFINITY:10*Math.log10(sum/(frames*2.)),peak==0?Double.NEGATIVE_INFINITY:20*Math.log10(peak),suppressed);
    }
}
