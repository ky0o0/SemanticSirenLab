package lab;
import javax.sound.sampled.*;
import java.io.*;
import java.nio.file.*;
import java.util.concurrent.atomic.*;
import java.util.function.*;
/** Real PCM music gain and independent cue. Unarmed mode never opens an output line. */
final class WarningAudio implements AutoCloseable {
    private volatile SourceDataLine musicLine,cueLine;private volatile boolean musicPlaying;
    private volatile boolean armed;private volatile double musicVolume=.1,cueVolume=.1;private volatile AudioEngine.Device device;
    private final AtomicLong musicGeneration=new AtomicLong(),cueGeneration=new AtomicLong();
    private final AtomicInteger cueRequests=new AtomicInteger(),cuePlayed=new AtomicInteger();private volatile long musicFrames;private volatile double appliedFactor=1;private volatile String status="Output OFF";
    private Runnable cueCompletion;
    synchronized void armed(boolean value){armed=value&&!Boolean.getBoolean("lab.testMode");status=armed?"Output enabled; indoor low-volume test only":"Output OFF; silent processing";if(!armed){closeLine(musicLine);musicLine=null;stopCue();}}
    boolean armed(){return armed;}
    void device(AudioEngine.Device value){device=value;}
    void volumes(double music,double cue){musicVolume=Math.max(0,Math.min(.25,music));cueVolume=Math.max(0,Math.min(.25,cue));}
    static short scale(short sample,double base,double factor){return (short)Math.round(Math.max(-32768,Math.min(32767,sample*base*factor)));}
    static byte[] builtinCue(){int n=(int)(44100*.24);byte[] pcm=new byte[n*4];for(int i=0;i<n;i++){double t=i/44100.;double edge=Math.min(1,Math.min(i/441.,(n-1-i)/441.));short v=(short)(Math.sin(2*Math.PI*(t<.12?880:660)*t)*.15*edge*32767);for(int ch=0;ch<2;ch++){pcm[i*4+ch*2]=(byte)v;pcm[i*4+ch*2+1]=(byte)(v>>8);}}return pcm;}
    static byte[] readPcm(Path file,double maxSeconds)throws Exception{
        try(AudioInputStream raw=AudioSystem.getAudioInputStream(file.toFile());AudioInputStream pcm=AudioSystem.getAudioInputStream(AudioEngine.STEREO,raw)){
            int max=(int)(44100*4*maxSeconds);byte[] bytes=pcm.readNBytes(max+4);if(bytes.length>max||bytes.length==0||bytes.length%4!=0)throw new IOException("Unsupported or too long PCM audio");return bytes;
        }
    }
    private SourceDataLine openLine()throws Exception{if(!armed)throw new IOException("Output not armed");AudioEngine.Device d=device;if(d==null)throw new IOException("Choose output device");SourceDataLine line=(SourceDataLine)AudioSystem.getMixer(d.info()).getLine(new DataLine.Info(SourceDataLine.class,AudioEngine.STEREO));try{line.open(AudioEngine.STEREO,4410*4);line.start();return line;}catch(Exception e){closeLine(line);throw e;}}
    void music(Path file,DoubleSupplier factor){
        stopMusic();long token=musicGeneration.get();musicPlaying=true;
        Thread t=new Thread(()->{try{byte[] original=readPcm(file,600);int offset=0;double prior=1;byte[] block=new byte[1024*4];long next=System.nanoTime();
            while(musicPlaying&&musicGeneration.get()==token){int n=Math.min(block.length,original.length-offset);double value=factor.getAsDouble();for(int i=0;i<n/4;i++)for(int c=0;c<2;c++){int at=offset+i*4+c*2;short raw=(short)((original[at]&255)|(original[at+1]<<8));short y=scale(raw,musicVolume,prior+(value-prior)*(i+1)/(n/4.));block[i*4+c*2]=(byte)y;block[i*4+c*2+1]=(byte)(y>>8);}appliedFactor=value;prior=value;musicFrames+=n/4;
                SourceDataLine line=null;synchronized(this){if(armed&&musicGeneration.get()==token){if(musicLine==null)musicLine=openLine();line=musicLine;}}if(line!=null&&armed&&musicGeneration.get()==token){line.write(block,0,n);next=System.nanoTime();}else{next+=(long)(n/4.*1e9/44100);PacedClock.await(next,()->musicPlaying&&musicGeneration.get()==token);}
                offset+=n;if(offset>=original.length)offset=0;
            }
        }catch(Exception e){status="Music stopped: "+e.getMessage();}finally{synchronized(this){if(musicGeneration.get()==token){musicPlaying=false;closeLine(musicLine);musicLine=null;}}}},"warning-music");t.setDaemon(true);t.start();
    }
    synchronized void cue(byte[] pcm,Runnable beforeActual,Runnable afterActual){
        cueRequests.incrementAndGet();if(!armed){status="Silent cue request (no output opened)";return;}
        stopCue();long token=cueGeneration.get();beforeActual.run();cueCompletion=afterActual;Thread t=new Thread(()->{SourceDataLine line=null;try{
            synchronized(this){if(!armed||cueGeneration.get()!=token)return;line=openLine();cueLine=line;}cuePlayed.incrementAndGet();byte[] scaled=pcm.clone();for(int i=0;i<scaled.length;i+=2){short x=(short)((pcm[i]&255)|(pcm[i+1]<<8));short y=scale(x,cueVolume,1);scaled[i]=(byte)y;scaled[i+1]=(byte)(y>>8);}
            int at=0;while(at<scaled.length&&armed&&cueGeneration.get()==token){int n=line.write(scaled,at,Math.min(2048,scaled.length-at));if(n<=0)break;at+=n;}
            long until=System.nanoTime()+500_000_000L;while(line.isOpen()&&line.available()<line.getBufferSize()&&System.nanoTime()<until&&armed&&cueGeneration.get()==token)PacedClock.await(System.nanoTime()+5_000_000L);
        }catch(Exception e){status="Cue output failed: "+e.getMessage();}finally{closeLine(line);synchronized(this){if(cueGeneration.get()==token){cueLine=null;completeCue();}}}},"warning-cue");t.setDaemon(true);t.start();
    }
    private static void closeLine(SourceDataLine line){if(line!=null)try{line.stop();line.flush();line.close();}catch(Exception ignored){}}
    private void completeCue(){Runnable done=cueCompletion;cueCompletion=null;if(done!=null)done.run();}
    synchronized void stopCue(){cueGeneration.incrementAndGet();SourceDataLine line=cueLine;cueLine=null;closeLine(line);completeCue();}
    synchronized void stopMusic(){musicPlaying=false;musicGeneration.incrementAndGet();SourceDataLine line=musicLine;musicLine=null;closeLine(line);}
    boolean musicPlaying(){return musicPlaying;}long musicFrames(){return musicFrames;}double appliedFactor(){return appliedFactor;}int cueRequests(){return cueRequests.get();}int cuePlayed(){return cuePlayed.get();}String status(){return status;}
    @Override public void close(){armed=false;stopCue();stopMusic();}
}
