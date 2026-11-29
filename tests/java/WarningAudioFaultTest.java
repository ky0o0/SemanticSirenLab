package lab;
import javax.sound.sampled.*;
import java.io.*;
import java.lang.reflect.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import java.util.function.*;

/** Every armed output uses our in-memory proxy. Never opens an AudioSystem line. */
public final class WarningAudioFaultTest {
    private static final List<String> checks=new ArrayList<>();
    private static void check(String label,boolean value){if(!value)throw new AssertionError(label);checks.add(label);}
    private static void await(BooleanSupplier ready)throws Exception{long end=System.nanoTime()+3_000_000_000L;while(!ready.getAsBoolean()&&System.nanoTime()<end)PacedClock.await(System.nanoTime()+2_000_000L);if(!ready.getAsBoolean())throw new AssertionError("Bounded software output condition timed out");}
    private static final class MemoryLine implements InvocationHandler {
        final String mode;final AtomicInteger writes=new AtomicInteger(),closes=new AtomicInteger();final ByteArrayOutputStream bytes=new ByteArrayOutputStream();final CountDownLatch entered=new CountDownLatch(1),release=new CountDownLatch(1);volatile boolean open=true;
        MemoryLine(String mode){this.mode=mode;}
        SourceDataLine proxy(){return (SourceDataLine)Proxy.newProxyInstance(getClass().getClassLoader(),new Class<?>[]{SourceDataLine.class},this);}
        public Object invoke(Object proxy,Method method,Object[] args)throws Throwable{
            return switch(method.getName()){
                case "write"->{writes.incrementAndGet();entered.countDown();if(mode.equals("stale")){release.await(3,TimeUnit.SECONDS);throw new IllegalStateException("injected old write failure");}if(mode.equals("throw"))throw new IllegalStateException("injected disconnected output");if(mode.equals("zero"))yield 0;if(mode.equals("unaligned"))yield 2;
                    int n=Math.min((int)args[2],mode.startsWith("partial")?16:(int)args[2]);synchronized(bytes){bytes.write((byte[])args[0],(int)args[1],n);}if(mode.equals("partial-music")&&captured().length>=8192)release.await(3,TimeUnit.SECONDS);yield n;}
                case "close"->{open=false;closes.incrementAndGet();if(!mode.equals("stale"))release.countDown();yield null;}
                case "isOpen","isRunning","isActive"->open;
                case "available","getBufferSize"->4096;
                case "getFormat"->AudioEngine.STEREO;
                case "getLineInfo"->new DataLine.Info(SourceDataLine.class,AudioEngine.STEREO);
                case "getControls"->new Control[0];
                case "getLongFramePosition","getMicrosecondPosition"->0L;
                case "getLevel"->0f;
                case "getFramePosition"->0;
                case "isControlSupported"->false;
                case "toString"->"Software-only memory audio line";
                case "hashCode"->System.identityHashCode(proxy);
                case "equals"->proxy==args[0];
                default->null;
            };
        }
        byte[] captured(){synchronized(bytes){return bytes.toByteArray();}}
    }
    public static void main(String[] args)throws Exception{
        // No testMode bypass in production: this process deliberately injects all lines.
        System.setProperty("lab.testMode","false");Path dir=Files.createTempDirectory(Path.of(args[0]).resolve(".runtime"),"audio-fault-");Path music=dir.resolve("constant-digital-test.wav");
        byte[] pcm=new byte[44100*4];for(int i=0;i<pcm.length;i+=2){pcm[i]=16;pcm[i+1]=39;}
        try(AudioInputStream in=new AudioInputStream(new ByteArrayInputStream(pcm),AudioEngine.STEREO,44100)){AudioSystem.write(in,AudioFileFormat.Type.WAVE,music.toFile());}
        try{
            AtomicInteger failed=new AtomicInteger(),after=new AtomicInteger();
            try(WarningAudio audio=new WarningAudio(()->{throw new IOException("injected open failure");})){
                audio.onFailure(message->failed.incrementAndGet());audio.armed(true);audio.cue(WarningAudio.builtinCue(),()->{},after::incrementAndGet);
                await(()->after.get()==1);check("cue open failure disarms all output and emits one failure",!audio.armed()&&failed.get()==1);check("failed open completed echo gate exactly once without played count",after.get()==1&&audio.cuePlayed()==0);
                audio.cue(WarningAudio.builtinCue(),()->{throw new AssertionError("Unarmed cue started actual output");},()->{});check("fault remains unarmed; no automatic retry",failed.get()==1&&audio.cuePlayed()==0);
            }
            for(String mode:List.of("throw","zero","unaligned"))for(boolean isMusic:new boolean[]{false,true}){
                MemoryLine line=new MemoryLine(mode);AtomicInteger faults=new AtomicInteger(),done=new AtomicInteger();
                try(WarningAudio audio=new WarningAudio(line::proxy)){
                    audio.onFailure(message->faults.incrementAndGet());audio.armed(true);
                    if(isMusic)audio.music(music,()->.5);else audio.cue(WarningAudio.builtinCue(),()->{},done::incrementAndGet);
                    await(()->faults.get()==1);check((isMusic?"music":"cue")+" "+mode+" write fails closed",!audio.armed()&&!audio.musicPlaying()&&line.closes.get()>0&&line.writes.get()<=1);
                    if(!isMusic){await(()->done.get()==1);check("cue "+mode+" failure releases echo gate once",done.get()==1);}
                }
            }
            MemoryLine musicOpen=new MemoryLine("partial-music");AtomicInteger musicFaults=new AtomicInteger();
            try(WarningAudio audio=new WarningAudio(()->{throw new IOException("injected music open failure");})){audio.onFailure(message->musicFaults.incrementAndGet());audio.armed(true);audio.music(music,()->1);await(()->musicFaults.get()==1);check("music open failure stops music and disarms",!audio.musicPlaying()&&!audio.armed());}
            AtomicInteger cueDone=new AtomicInteger(),partialFaults=new AtomicInteger();MemoryLine partial=new MemoryLine("partial");
            try(WarningAudio audio=new WarningAudio(partial::proxy)){audio.onFailure(message->partialFaults.incrementAndGet());audio.armed(true);byte[] cue=WarningAudio.builtinCue();audio.cue(cue,()->{},cueDone::incrementAndGet);await(()->cueDone.get()==1);check("partial cue writes preserve all requested PCM frames",partial.captured().length==cue.length&&partialFaults.get()==0&&audio.armed());}
            try(WarningAudio audio=new WarningAudio(musicOpen::proxy)){audio.onFailure(message->partialFaults.incrementAndGet());audio.armed(true);audio.music(music,()->1);await(()->musicOpen.captured().length>=4096);audio.stopMusic();byte[] received=musicOpen.captured();boolean equal=true;for(int i=0;i<4096;i+=2)equal&=(short)((received[i]&255)|(received[i+1]<<8))==1000;check("partial music writes preserve first full block and gain",equal&&partialFaults.get()==0);}
            MemoryLine old=new MemoryLine("stale");AtomicInteger staleFaults=new AtomicInteger(),completed=new AtomicInteger();
            try(WarningAudio audio=new WarningAudio(old::proxy)){audio.onFailure(message->staleFaults.incrementAndGet());audio.armed(true);audio.cue(WarningAudio.builtinCue(),()->{},completed::incrementAndGet);check("stale write entered software proxy",old.entered.await(3,TimeUnit.SECONDS));audio.stopCue();old.release.countDown();await(()->Thread.getAllStackTraces().keySet().stream().noneMatch(t->t.isAlive()&&t.getName().equals("warning-cue")));check("cancelled old failure cannot disarm a newer generation",audio.armed()&&staleFaults.get()==0&&completed.get()==1);}
            System.setProperty("lab.testMode","true");AtomicInteger guardOpens=new AtomicInteger();try(WarningAudio audio=new WarningAudio(()->{guardOpens.incrementAndGet();throw new AssertionError("Guard bypass");})){audio.armed(true);audio.cue(WarningAudio.builtinCue(),()->{},()->{});check("testMode still prevents any output factory call",!audio.armed()&&guardOpens.get()==0);}
            await(()->Thread.getAllStackTraces().keySet().stream().noneMatch(t->t.isAlive()&&(t.getName().equals("warning-cue")||t.getName().equals("warning-music"))));check("all own output workers terminated",true);
            Files.writeString(Path.of(args[1]),Json.pretty(Map.of("passed",true,"checks",checks,"java_runtime",System.getProperty("java.runtime.version"),"physical_audio_opened",false,"model_loaded",false,"scope","In-memory SourceDataLine proxy fault injection; not physical unplug/listening proof")));System.out.println("PASS "+checks.size()+" software-only audio fault checks");
        }finally{Files.deleteIfExists(music);Files.deleteIfExists(dir);}
    }
}
