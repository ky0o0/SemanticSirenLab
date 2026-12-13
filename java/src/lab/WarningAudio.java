package lab;
import javax.sound.sampled.*;
import java.io.*;
import java.nio.file.*;
import java.util.concurrent.atomic.*;
import java.util.function.*;
/** Real PCM music gain and independent cue. Unarmed mode never opens an output line. */
final class WarningAudio implements AutoCloseable {
    @FunctionalInterface interface LineFactory {SourceDataLine open()throws Exception;}
    private final LineFactory testLines;
    private volatile Consumer<String> failureListener=message->{};
    WarningAudio(){this(null);}
    /** Package-local software test seam; ordinary App construction uses physical-device factory. */
    WarningAudio(LineFactory testLines){this.testLines=testLines;}
    void onFailure(Consumer<String> listener){failureListener=java.util.Objects.requireNonNull(listener);}
    private volatile SourceDataLine musicLine,cueLine;private volatile boolean musicPlaying;
    private volatile boolean armed;private volatile double musicVolume=.1,cueVolume=.1;private volatile AudioEngine.Device device;
    private final AtomicLong musicGeneration=new AtomicLong(),cueGeneration=new AtomicLong();
    private final AtomicInteger cueRequests=new AtomicInteger(),cuePlayed=new AtomicInteger();private volatile long musicFrames;private volatile double appliedFactor=1;private volatile String status="Output OFF";
    private Runnable cueCompletion;
    synchronized void armed(boolean value){armed=value;status=armed?"Output enabled; indoor low-volume test only":"Output OFF; silent processing";if(!armed){closeLine(musicLine);musicLine=null;stopCue();}}
    boolean armed(){return armed;}
    void device(AudioEngine.Device value){device=value;}
    synchronized void volumes(double music,double cue){
        if(!Double.isFinite(music)||!Double.isFinite(cue))throw new IllegalArgumentException("Nonfinite gain");
        musicVolume=Math.max(0,Math.min(.25,music));
        cueVolume=Math.max(0,Math.min(.25,cue));
        if(cueVolume==0&&cueCompletion!=null)stopCue();
    }
    boolean cueAudibleRequested(){return armed&&cueVolume>0;}
    static short scale(short sample,double base,double factor){return (short)Math.round(Math.max(-32768,Math.min(32767,sample*base*factor)));}
    static byte[] builtinCue(){int n=(int)(44100*.24);byte[] pcm=new byte[n*4];for(int i=0;i<n;i++){double t=i/44100.;double edge=Math.min(1,Math.min(i/441.,(n-1-i)/441.));short v=(short)(Math.sin(2*Math.PI*(t<.12?880:660)*t)*.15*edge*32767);for(int ch=0;ch<2;ch++){pcm[i*4+ch*2]=(byte)v;pcm[i*4+ch*2+1]=(byte)(v>>8);}}return pcm;}
    static byte[] readPcm(Path file,double maxSeconds)throws Exception{
        try(AudioInputStream raw=AudioSystem.getAudioInputStream(file.toFile());AudioInputStream pcm=AudioSystem.getAudioInputStream(AudioEngine.STEREO,raw)){
            int max=(int)(44100*4*maxSeconds);byte[] bytes=pcm.readNBytes(max+4);if(bytes.length>max||bytes.length==0||bytes.length%4!=0)throw new IOException("Unsupported or too long PCM audio");return bytes;
        }
    }
    private SourceDataLine openLine()throws Exception{if(!armed)throw new IOException("Output not armed");if(testLines!=null)return testLines.open();AudioEngine.Device d=device;if(d==null)throw new IOException("Choose output device");SourceDataLine line=(SourceDataLine)AudioSystem.getMixer(d.info()).getLine(new DataLine.Info(SourceDataLine.class,AudioEngine.STEREO));try{line.open(AudioEngine.STEREO,4410*4);line.start();return line;}catch(Exception e){closeLine(line);throw e;}}
    void music(Path file,DoubleSupplier factor){
        stopMusic();long token=musicGeneration.get();musicPlaying=true;
        Thread t=new Thread(()->{try{byte[] original=readPcm(file,600);int offset=0;double prior=1;byte[] block=new byte[1024*4];long next=System.nanoTime();
            while(musicPlaying&&musicGeneration.get()==token){int n=Math.min(block.length,original.length-offset);double value=factor.getAsDouble();for(int i=0;i<n/4;i++)for(int c=0;c<2;c++){int at=offset+i*4+c*2;short raw=(short)((original[at]&255)|(original[at+1]<<8));short y=scale(raw,musicVolume,prior+(value-prior)*(i+1)/(n/4.));block[i*4+c*2]=(byte)y;block[i*4+c*2+1]=(byte)(y>>8);}appliedFactor=value;prior=value;musicFrames+=n/4;
                SourceDataLine line=null;synchronized(this){if(armed&&musicGeneration.get()==token){if(musicLine==null)musicLine=openLine();line=musicLine;}}if(line!=null&&armed&&musicGeneration.get()==token){writeFully(line,block,n,()->armed&&musicPlaying&&musicGeneration.get()==token,false);next=System.nanoTime();}else{next+=(long)(n/4.*1e9/44100);PacedClock.await(next,()->musicPlaying&&musicGeneration.get()==token);}
                offset+=n;if(offset>=original.length)offset=0;
            }
        }catch(Exception e){outputFailed(false,token,e);}finally{synchronized(this){if(musicGeneration.get()==token){musicPlaying=false;closeLine(musicLine);musicLine=null;}}}},"warning-music");t.setDaemon(true);t.start();
    }
    synchronized void cue(byte[] pcm,Runnable beforeActual,Runnable afterActual){
        // Zero cue gain is the visual + ducking condition. Do not open a line,
        // suppress capture, or throw away the next detector window for silence.
        cueRequests.incrementAndGet();if(!cueAudibleRequested()){status="Silent cue request (no output opened)";return;}
        stopCue();double gain=cueVolume;long token=cueGeneration.get();beforeActual.run();cueCompletion=afterActual;Thread t=new Thread(()->{SourceDataLine line=null;try{
            synchronized(this){if(!armed||cueGeneration.get()!=token)return;line=openLine();cueLine=line;}byte[] scaled=pcm.clone();for(int i=0;i<scaled.length;i+=2){short x=(short)((pcm[i]&255)|(pcm[i+1]<<8));short y=scale(x,gain,1);scaled[i]=(byte)y;scaled[i+1]=(byte)(y>>8);}
            writeFully(line,scaled,scaled.length,()->armed&&cueGeneration.get()==token,true);
            long until=System.nanoTime()+500_000_000L;while(line.isOpen()&&line.available()<line.getBufferSize()&&System.nanoTime()<until&&armed&&cueGeneration.get()==token)PacedClock.await(System.nanoTime()+5_000_000L);
        }catch(Exception e){outputFailed(true,token,e);}finally{closeLine(line);synchronized(this){if(cueGeneration.get()==token){cueLine=null;completeCue();}}}},"warning-cue");t.setDaemon(true);t.start();
    }
    private void writeFully(SourceDataLine line,byte[] pcm,int length,BooleanSupplier current,boolean cue)throws IOException{
        int at=0;boolean counted=false;
        while(at<length&&current.getAsBoolean()){
            int requested=Math.min(2048,length-at),n=line.write(pcm,at,requested);
            if(!current.getAsBoolean())return; // A deliberate close can unblock a pending write.
            if(n<=0||n>requested||n%4!=0)throw new IOException("Output write made invalid PCM progress");
            if(cue&&!counted){cuePlayed.incrementAndGet();counted=true;}at+=n;
        }
    }
    private void outputFailed(boolean cue,long token,Exception error){
        String message=(cue?"Cue":"Music")+" output failed: "+error.getMessage();Consumer<String> notify;
        synchronized(this){
            if((cue?cueGeneration.get():musicGeneration.get())!=token)return;
            if(!armed){status=message;return;}
            // Invalidate both workers before closing lines; a second or cancelled
            // failure must not re-notify, retry output or disturb a newer generation.
            armed=false;stopMusic();stopCue();status=message;notify=failureListener;
        }
        notify.accept(message);
    }
    private static void closeLine(SourceDataLine line){if(line==null)return;try{line.stop();}catch(Exception ignored){}try{line.flush();}catch(Exception ignored){}try{line.close();}catch(Exception ignored){}}
    private void completeCue(){Runnable done=cueCompletion;cueCompletion=null;if(done!=null)done.run();}
    synchronized void stopCue(){cueGeneration.incrementAndGet();SourceDataLine line=cueLine;cueLine=null;closeLine(line);completeCue();}
    synchronized void stopMusic(){musicPlaying=false;musicGeneration.incrementAndGet();SourceDataLine line=musicLine;musicLine=null;closeLine(line);}
    boolean musicPlaying(){return musicPlaying;}long musicFrames(){return musicFrames;}double appliedFactor(){return appliedFactor;}int cueRequests(){return cueRequests.get();}int cuePlayed(){return cuePlayed.get();}String status(){return status;}
    @Override public void close(){armed=false;stopCue();stopMusic();}
}
