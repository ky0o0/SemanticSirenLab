package lab;

import javax.sound.sampled.*;
import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.atomic.*;

/** Synthetic control signals test software semantics, never stand in for measured AI accuracy. */
public final class SimulationTest {
    static void require(boolean value,String message){if(!value)throw new AssertionError(message);}
    static WarningBackend.Score score(long end,double siren){return new WarningBackend.Score(end,5,1,1,0,0,siren,0,0,0,6);}
    static void wav(Path path,int seconds,int value)throws Exception{byte[] pcm=new byte[44100*seconds*4];for(int i=0;i<pcm.length;i+=2){pcm[i]=(byte)value;pcm[i+1]=(byte)(value>>8);}try(AudioInputStream in=new AudioInputStream(new ByteArrayInputStream(pcm),AudioEngine.STEREO,44100L*seconds)){AudioSystem.write(in,AudioFileFormat.Type.WAVE,path.toFile());}}
    static int sample(Path path,double seconds)throws Exception{try(AudioInputStream in=PcmTransport.open(path)){long n=Math.round(seconds*44100)*4;while(n>0){long got=in.skip(n);if(got<=0)throw new EOFException();n-=got;}byte[] frame=new byte[4];if(in.read(frame)!=4)throw new EOFException();return(short)((frame[0]&255)|(frame[1]<<8));}}
    public static void main(String[] args)throws Exception{
        System.setProperty("lab.testMode","true");Path root=Path.of(args[0]),dir=Path.of(args[1]);Files.createDirectories(dir);Ui.initialize(root);Path music=dir.resolve("synthetic-constant.wav");wav(music,4,5000);List<String> checks=new ArrayList<>();
        var config=new WarningState.Config(.35,.35,2,.2,8,.5,.5);
        List<SimulationRender.Event> events=List.of(new SimulationRender.Event(44100,score(44100,.9)),new SimulationRender.Event(65268,score(65268,.9)),new SimulationRender.Event(88200,score(88200,0)),new SimulationRender.Event(109368,score(109368,0)));
        var rendered=SimulationRender.mix(dir.resolve("duck"),music,music,132300,events,config,new byte[0],.1,.1,()->false);
        require(sample(rendered.wav(),1.47)==5000,"Music ducked before confirmation");checks.add("causal: no duck before second confirmed window");
        require(Math.abs(sample(rendered.wav(),1.56)-3667)<40,"150ms attack incorrect");checks.add("150ms linear attack");
        require(sample(rendered.wav(),1.8)==2500,"Expected relative 50% music");checks.add("steady duck exactly 50% for controlled PCM");
        require(sample(rendered.wav(),2.7)>2500&&sample(rendered.wav(),2.7)<5000,"Restore is not smooth");checks.add("smooth release after low evidence and hold");
        require(sample(rendered.wav(),3.6)==5000&&rendered.frames()==176400,"Whole music or restore missing");checks.add("complete music retained and restored");
        require(rendered.cues()==1,"Repeated high evidence replayed cue");checks.add("one cue under latch/cooldown");
        var noTarget=SimulationRender.mix(dir.resolve("negative"),music,music,44100,List.of(),config,new byte[0],.1,.1,()->false);
        require(sample(noTarget.wav(),.5)==5000&&sample(noTarget.wav(),3.5)==5000&&noTarget.attenuation()==1&&noTarget.cues()==0,"No-target music changed");checks.add("no-target control: reference music unchanged, no cue");
        byte[] loudCue=new byte[44100*2*4];for(int i=0;i<loudCue.length;i+=2){loudCue[i]=(byte)32000;loudCue[i+1]=(byte)(32000>>8);}
        var loud=SimulationRender.mix(dir.resolve("limiter"),music,music,88200,events.subList(0,2),new WarningState.Config(.35,.35,2,.2,8,.5,.1),loudCue,.1,.25,()->false);
        require(loud.attenuation()<1&&loud.frames()>=65268+88200,"Cue tail or clipping prevention missing");checks.add("constant peak attenuation prevents clipping and retains cue tail");
        try{SimulationRender.mix(dir.resolve("cancel"),music,music,44100,List.of(),config,new byte[0],.1,.1,()->true);throw new AssertionError("Cancel ignored");}catch(InterruptedException expected){checks.add("render cancellation before output; source retained");}
        AtomicInteger opens=new AtomicInteger();AtomicReference<String> failure=new AtomicReference<>();
        try(PcmTransport player=new PcmTransport(()->true,()->null,()->.1,()->1,failure::set,device->{opens.incrementAndGet();throw new AssertionError("Physical output forbidden");})){
            player.load(music);player.play(false);Thread.sleep(150);require(player.position()>0,"Silent transport did not advance");player.pause();long paused=player.position();Thread.sleep(70);require(player.position()==paused,"Paused clock advanced");checks.add("silent transport advances and pause holds position");
            player.seek(44100*3L);player.play(false);Thread.sleep(100);require(player.position()>=44100*3L,"Seek position lost");checks.add("seek then resume stays on independent track position");
            player.seek(176400-882);Thread.sleep(120);require(!player.playing()&&player.position()==176400,"EOF not bounded");require(opens.get()==0&&failure.get()==null,"Test mode opened output or failed");checks.add("EOF and test-mode hardware gate, zero device opens even if armed supplier true");
        }
        require(Ui.missing.isEmpty(),"Missing locale keys: "+Ui.missing);Files.writeString(dir.resolve("summary.json"),Json.pretty(Map.of("passed",true,"checks",checks,"java_runtime",System.getProperty("java.runtime.version"),"model_loaded",false,"synthetic_fixtures",true,"physical_output_opened",false,"physical_microphone_opened",false)));System.out.println("PASS "+checks.size()+" synthetic render/transport checks; not AI accuracy");
    }
}
