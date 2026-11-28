package lab;
/** 可独立验证的音量/限幅函数；左右声道在同一帧应用相同增益，避免引入声道差异。 */
final class AudioDsp {
    private double smoothed;
    void reset(){smoothed=0;}
    int render(float[] source,float[] target,double gain,boolean enabled){
        if(!Double.isFinite(gain))throw new IllegalArgumentException("Nonfinite gain");
        double desired=enabled?Math.max(0,Math.min(.25,gain)):0;int clipped=0;
        for(int frame=0;frame<source.length/2;frame++){
            smoothed+=(desired-smoothed)/220.5;
            for(int ch=0;ch<2;ch++){
                float input=source[frame*2+ch];if(!Float.isFinite(input))throw new IllegalArgumentException("Nonfinite audio");
                double v=enabled?input*smoothed:0;if(Math.abs(v)>.15)clipped++;
                target[frame*2+ch]=(float)Math.max(-.15,Math.min(.15,v));
            }
        }
        return clipped;
    }
}
