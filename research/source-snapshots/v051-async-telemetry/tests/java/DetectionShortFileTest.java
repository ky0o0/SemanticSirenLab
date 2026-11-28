package lab;
import java.nio.file.*;
import java.io.*;
import java.util.*;
import java.util.concurrent.*;
import javax.sound.sampled.*;
/** Programmatic digital-silence fixture, not a real recording or accuracy test. */
public final class DetectionShortFileTest {
    public static void main(String[] args)throws Exception{
        System.setProperty("lab.testMode","true");Path root=Path.of(args[0]),file=root.resolve(".runtime/short-file-"+UUID.randomUUID()+".wav");int frames=12348;Files.createDirectories(file.getParent());
        try(AudioInputStream input=new AudioInputStream(new ByteArrayInputStream(new byte[frames*4]),AudioEngine.STEREO,frames)){AudioSystem.write(input,AudioFileFormat.Type.WAVE,file.toFile());}
        List<WarningBackend.Score> scores=new ArrayList<>();List<Double> seconds=new ArrayList<>();CountDownLatch done=new CountDownLatch(1);String[] finish={""};
        DetectionEngine engine=new DetectionEngine(root,new DetectionEngine.Listener(){public void score(WarningBackend.Score s,double t){scores.add(s);seconds.add(t);}public void status(String s){}public void finished(String s){finish[0]=s;done.countDown();}});
        try{engine.start(file,null,false);if(!done.await(75,TimeUnit.SECONDS))throw new AssertionError("Short file inference timeout");if(finish[0].contains("错误")||scores.size()!=1||scores.get(0).inputEndFrame()!=WarningBackend.WINDOW||Math.abs(seconds.get(0)-.28)>1e-9)throw new AssertionError("Short file did not produce exactly one labelled zero-padded model window");System.out.println("PASS 0.28s digital-silence file: 12348 real frames, 30650 artificial context frames, one actual model result; no playback");}finally{engine.close();Files.deleteIfExists(file);}
    }
}
