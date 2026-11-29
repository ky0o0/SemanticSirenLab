package lab;
import java.nio.file.*;
import java.io.*;
import java.util.*;
import java.util.concurrent.atomic.*;
/** Wall-clock software transport stress, synthetic PCM and forced silent mode. No AI. */
public final class PcmTransportSoak {
    public static void main(String[] args)throws Exception{
        System.setProperty("lab.testMode","true");Path directory=Path.of(args[0]);int seconds=Integer.parseInt(args[1]);if(seconds<60||seconds>600)throw new IllegalArgumentException("Bounded 60..600s soak required");Files.createDirectories(directory);Path source=directory.resolve("synthetic-constant.wav");SimulationTest.wav(source,4,5000);
        AtomicReference<String> failure=new AtomicReference<>();AtomicInteger opens=new AtomicInteger();AtomicReference<Double> factor=new AtomicReference<>(1.);long started=System.nanoTime(),nextAction=started+2_000_000_000L;int seeks=0,pauses=0;long processed;
        try(PcmTransport transport=new PcmTransport(()->false,()->null,()->.1,()->factor.get(),failure::set,device->{opens.incrementAndGet();throw new AssertionError("Soak cannot open physical output");});BufferedWriter csv=Files.newBufferedWriter(directory.resolve("transport.csv"))){
            transport.load(source);transport.play(true);csv.write("elapsed_seconds,position_frames,processed_frames,playing,last_applied_factor,heap_used_bytes\n");
            while(System.nanoTime()-started<seconds*1_000_000_000L){
                long now=System.nanoTime();if(failure.get()!=null)throw new AssertionError(failure.get());if(!transport.playing())throw new AssertionError("Loop transport stopped unexpectedly");if(transport.position()<0||transport.position()>transport.frames())throw new AssertionError("Position outside source");
                if(now>=nextAction){transport.seek((seeks*7919L)%transport.frames());factor.set(seeks%2==0?.5:1);seeks++;if(seeks%5==0){transport.pause();long held=transport.position();Thread.sleep(40);if(transport.position()!=held)throw new AssertionError("Pause clock drift");transport.play(true);pauses++;}nextAction=now+2_000_000_000L;}
                Runtime runtime=Runtime.getRuntime();csv.write(String.format(Locale.ROOT,"%.6f,%d,%d,%s,%.5f,%d%n",(now-started)/1e9,transport.position(),transport.processedFrames(),transport.playing(),transport.appliedFactor(),runtime.totalMemory()-runtime.freeMemory()));csv.flush();Thread.sleep(250);
            }processed=transport.processedFrames();
        }
        Thread.sleep(100);boolean threadsClosed=Thread.getAllStackTraces().keySet().stream().noneMatch(t->t.isAlive()&&t.getName().equals("preview-transport"));if(!threadsClosed||opens.get()!=0||processed<=0)throw new AssertionError("Transport resources or hardware gate failed");
        Files.writeString(directory.resolve("summary.json"),Json.pretty(Map.of("passed",true,"wall_seconds",(System.nanoTime()-started)/1e9,"requested_seconds",seconds,"seek_actions",seeks,"pause_resume_actions",pauses,"processed_frames",processed,"transport_threads_closed",threadsClosed,"physical_output_opened",false,"model_loaded",false,"scope","Synthetic file-only silent looping/seek/pause stress; no AI, acoustic continuity or hardware claim")));System.out.println("PASS "+seconds+"s silent transport soak, "+seeks+" seeks / "+pauses+" pause-resumes");
    }
}
