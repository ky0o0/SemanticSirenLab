package lab;

import javax.sound.sampled.*;
import java.io.*;
import java.nio.file.*;
import java.util.function.*;

/** Bounded-memory PCM transport. Silent mode advances a real clock without opening a device. */
final class PcmTransport implements AutoCloseable {
    interface Lines { SourceDataLine open(AudioEngine.Device device) throws Exception; }
    private final BooleanSupplier armed;
    private final Supplier<AudioEngine.Device> device;
    private final DoubleSupplier volume,factor;
    private final Consumer<String> failure;
    private final Lines lines;
    private volatile Path file;
    private volatile long frames,position,seek=-1,generation;
    private volatile boolean playing,loop,closed;
    private volatile double appliedFactor=1;private volatile long processedFrames;private volatile double levelDbfs=Double.NEGATIVE_INFINITY;private volatile long levelNanos;
    private volatile SourceDataLine line;
    private Thread thread;
    PcmTransport(BooleanSupplier armed,Supplier<AudioEngine.Device> device,DoubleSupplier volume,DoubleSupplier factor,Consumer<String> failure){
        this(armed,device,volume,factor,failure,selected->{
            DataLine.Info info=new DataLine.Info(SourceDataLine.class,AudioEngine.STEREO);
            SourceDataLine out=selected==null?(SourceDataLine)AudioSystem.getLine(info):(SourceDataLine)AudioSystem.getMixer(selected.info()).getLine(info);
            try{out.open(AudioEngine.STEREO,882*4*4);out.start();return out;}catch(Exception e){try{out.close();}catch(Exception ignored){}throw e;}
        });
    }
    PcmTransport(BooleanSupplier armed,Supplier<AudioEngine.Device> device,DoubleSupplier volume,DoubleSupplier factor,Consumer<String> failure,Lines lines){this.armed=armed;this.device=device;this.volume=volume;this.factor=factor;this.failure=failure;this.lines=lines;}
    static AudioInputStream open(Path path)throws Exception{
        AudioInputStream input=AudioSystem.getAudioInputStream(path.toFile());
        if(!input.getFormat().matches(AudioEngine.STEREO)||input.getFrameLength()<=0){input.close();throw new IOException("Expected nonempty 44.1kHz stereo PCM16 WAV");}
        return input;
    }
    synchronized void load(Path path)throws Exception{stop();try(AudioInputStream in=open(path)){file=path;frames=in.getFrameLength();position=0;}}
    synchronized void play(boolean repeat){if(file==null||closed||playing)return;if(position>=frames)position=0;loop=repeat;playing=true;seek=position;long id=++generation;thread=new Thread(()->run(id),"preview-transport");thread.setDaemon(true);thread.start();}
    synchronized void pause(){playing=false;generation++;closeLine();if(thread!=null)thread.interrupt();}
    synchronized void stop(){pause();position=0;seek=0;}
    synchronized void seek(long frame){position=Math.max(0,Math.min(frames,frame));seek=position;closeLine();if(thread!=null)thread.interrupt();}
    synchronized void outputPolicyChanged(){closeLine();if(thread!=null)thread.interrupt();}
    long frames(){return frames;}long position(){return position;}boolean playing(){return playing;}Path file(){return file;}double appliedFactor(){return appliedFactor;}
    /** Uncalibrated RMS of the post-gain PCM last handed to output; negative infinity when not playing or stale (>300ms). */
    double levelDbfs(){return !playing||System.nanoTime()-levelNanos>300_000_000L?Double.NEGATIVE_INFINITY:levelDbfs;}
    static double pcmRmsDbfs(byte[] pcm,int count){double sum=0;int n=count/2;for(int i=0;i+1<count;i+=2){double x=(short)((pcm[i]&255)|(pcm[i+1]<<8))/32768.;sum+=x*x;}return n<=0||sum==0?Double.NEGATIVE_INFINITY:10*Math.log10(sum/n);}long processedFrames(){return processedFrames;}
    private synchronized SourceDataLine output(long id)throws Exception{
        if(id!=generation||!playing)return null;
        if(!armed.getAsBoolean()){closeLine();return null;}
        if(line==null)line=lines.open(device.get());return line;
    }
    private synchronized void closeLine(){SourceDataLine old=line;line=null;if(old!=null){try{old.stop();}catch(Exception ignored){}try{old.flush();}catch(Exception ignored){}try{old.close();}catch(Exception ignored){}}}
    private void run(long id){
        AudioInputStream input=null;
        try{
            byte[] pcm=new byte[882*4];long deadline=System.nanoTime();
            while(playing&&id==generation){
                long target;
                synchronized(this){target=seek;seek=-1;}
                if(input==null||target>=0){if(input!=null)input.close();input=open(file);long bytes=Math.max(0,target)*4;while(bytes>0){long n=input.skip(bytes);if(n<=0)throw new EOFException("Cannot seek PCM");bytes-=n;}deadline=System.nanoTime();}
                int count=input.read(pcm,0,pcm.length);
                if(count<0){synchronized(this){if(id!=generation)break;if(loop){position=0;seek=0;continue;}playing=false;}break;}
                if(count==0||count%4!=0)throw new IOException("Invalid PCM read");
                double factorValue=Math.max(0,Math.min(1,factor.getAsDouble()));double gain=Math.max(0,Math.min(.25,volume.getAsDouble()))*factorValue;
                for(int i=0;i<count;i+=2){short sample=(short)((pcm[i]&255)|(pcm[i+1]<<8));int out=(int)Math.round(sample*gain);pcm[i]=(byte)out;pcm[i+1]=(byte)(out>>8);}
                levelDbfs=pcmRmsDbfs(pcm,count);levelNanos=System.nanoTime();appliedFactor=factorValue;processedFrames+=count/4;SourceDataLine out=output(id);
                if(out!=null){int written=0;while(written<count&&id==generation&&playing&&seek<0&&armed.getAsBoolean()&&line==out){int n;try{n=out.write(pcm,written,count-written);}catch(Exception e){if(id!=generation||!playing||seek>=0||!armed.getAsBoolean()||line!=out)break;throw e;}if(id!=generation||!playing||seek>=0||!armed.getAsBoolean()||line!=out)break;if(n<=0||n>count-written||n%4!=0)throw new IOException("Invalid preview output write");written+=n;}}
                deadline+=(count/4)*1_000_000_000L/44100;
                while(id==generation&&playing&&seek<0&&System.nanoTime()<deadline){java.util.concurrent.locks.LockSupport.parkNanos(Math.min(10_000_000L,deadline-System.nanoTime()));Thread.interrupted();}
                synchronized(this){if(id==generation&&seek<0)position=Math.min(frames,position+count/4);}
            }
        }catch(Exception e){if(id==generation&&playing){playing=false;failure.accept("Preview output stopped: "+e);}}
        finally{if(input!=null)try{input.close();}catch(IOException ignored){}synchronized(this){if(id==generation)closeLine();}}
    }
    @Override public void close(){Thread old;synchronized(this){closed=true;stop();old=thread;}if(old!=null&&old!=Thread.currentThread())try{old.join(500);}catch(InterruptedException e){Thread.currentThread().interrupt();}}
}
