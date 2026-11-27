package lab;
import javax.sound.sampled.*;
import java.nio.file.*;
import java.util.concurrent.atomic.*;
import java.util.function.*;
/** 仅在用户点击试听后打开输出；不连接麦克风，不自动播放。 */
final class SafePlayer implements AutoCloseable {
    private final AtomicLong generation=new AtomicLong();private volatile SourceDataLine line;private volatile AudioInputStream stream;
    private volatile double previewGain=.10;
    void setGain(double value){if(!Double.isFinite(value))throw new IllegalArgumentException("Invalid preview gain");previewGain=Math.max(0,Math.min(.25,value));}
    synchronized void stop(){generation.incrementAndGet();SourceDataLine out=line;line=null;if(out!=null){out.stop();out.flush();out.close();}AudioInputStream in=stream;stream=null;if(in!=null)try{in.close();}catch(Exception ignored){}}
    void play(Path file,AudioEngine.Device device,double gain,Consumer<String> status){
        stop();setGain(gain);long token=generation.get();
        Thread thread=new Thread(()->{
            try(AudioInputStream original=AudioSystem.getAudioInputStream(file.toFile());AudioInputStream pcm=AudioSystem.getAudioInputStream(AudioEngine.STEREO,original)){
                if(device==null)throw new IllegalArgumentException("未选择输出设备");
                SourceDataLine out=(SourceDataLine)AudioSystem.getMixer(device.info()).getLine(new DataLine.Info(SourceDataLine.class,AudioEngine.STEREO));
                try{
                    out.open(AudioEngine.STEREO,4410*4);
                    synchronized(this){if(generation.get()!=token){out.close();return;}line=out;stream=pcm;}
                    byte[] raw=new byte[832*4],encoded=new byte[raw.length];float[] samples=new float[1664],played=new float[1664];AudioDsp dsp=new AudioDsp();
                    out.start();status.accept("低音量试听中；可立即停止");
                    int n;while(generation.get()==token&&(n=pcm.read(raw))>=0){if(n==0)continue;int frames=n/4;AudioEngine.decodeInto(raw,2,frames,samples,0);dsp.render(samples,played,previewGain,true);AudioEngine.encodeInto(played,encoded);int written=out.write(encoded,0,frames*4);if(written!=frames*4&&generation.get()==token)throw new IllegalStateException("输出设备中断");}
                    long until=System.nanoTime()+150_000_000L;
                    while(generation.get()==token&&out.isOpen()&&out.available()<out.getBufferSize()&&System.nanoTime()<until)Thread.sleep(2);
                }finally{out.close();synchronized(this){if(generation.get()==token){line=null;stream=null;}}}
                if(generation.get()==token)status.accept("试听结束；输出关闭");
            }catch(Exception e){if(generation.get()==token)status.accept("试听失败，输出已关闭："+e.getMessage());}
        },"safe-preview");thread.setDaemon(true);thread.start();
    }
    @Override public void close(){stop();}
}
