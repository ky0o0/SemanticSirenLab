package lab;
import javax.sound.sampled.*;
import java.lang.reflect.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.atomic.*;
import java.util.concurrent.*;
/** Injected software lines only; deliberately never asks AudioSystem for hardware. */
public final class PcmTransportFaultTest {
    public static void main(String[] args)throws Exception{
        System.setProperty("lab.testMode","false");Path dir=Path.of(args[1]);Files.createDirectories(dir);Path music=dir.resolve("synthetic.wav");SimulationTest.wav(music,1,5000);List<String> checks=new ArrayList<>();
        for(String mode:List.of("partial","zero","unaligned","throw","open")){
            AtomicInteger writes=new AtomicInteger(),closes=new AtomicInteger(),stops=new AtomicInteger(),opens=new AtomicInteger();AtomicReference<String> failure=new AtomicReference<>();
            SourceDataLine line=(SourceDataLine)Proxy.newProxyInstance(PcmTransportFaultTest.class.getClassLoader(),new Class<?>[]{SourceDataLine.class},(proxy,method,values)->{
                switch(method.getName()){
                    case "write":writes.incrementAndGet();if(mode.equals("throw"))throw new IllegalStateException("injected output failure");return mode.equals("zero")?0:mode.equals("unaligned")?1:Math.min(64,(Integer)values[2]);
                    case "stop":stops.incrementAndGet();if(mode.equals("throw"))throw new IllegalStateException("injected stop failure");return null;
                    case "flush":return null;
                    case "close":closes.incrementAndGet();return null;
                    default:throw new AssertionError("Unexpected line method "+method.getName());
                }
            });
            try(PcmTransport player=new PcmTransport(()->true,()->null,()->.1,()->.5,failure::set,d->{opens.incrementAndGet();if(mode.equals("open"))throw new LineUnavailableException("injected");return line;})){
                player.load(music);player.play(false);long deadline=System.nanoTime()+2_000_000_000L;while(System.nanoTime()<deadline&&(mode.equals("partial")?player.position()<882:failure.get()==null))Thread.sleep(5);
                if(mode.equals("partial")){SimulationTest.require(writes.get()>1&&player.position()>=882&&failure.get()==null&&player.appliedFactor()==.5,"Partial PCM writes lost/failed");checks.add("short aligned writes completed without loss and applied 50% factor");}
                else{SimulationTest.require(failure.get()!=null&&!player.playing(),"Fault did not stop transport: "+mode);checks.add(mode+" error stops transport and reports failure");}
            }
            SimulationTest.require(opens.get()==1,"Retried device after fault");if(!mode.equals("open"))SimulationTest.require(stops.get()>=1&&closes.get()>=1,"Cleanup aborted after stop error");
        }
        AtomicBoolean enabled=new AtomicBoolean(true);AtomicInteger openings=new AtomicInteger(),writes=new AtomicInteger();AtomicReference<String> failure=new AtomicReference<>();CountDownLatch entered=new CountDownLatch(1),closed=new CountDownLatch(1);
        try(PcmTransport player=new PcmTransport(enabled::get,()->null,()->.1,()->1,failure::set,d->{int instance=openings.incrementAndGet();return(SourceDataLine)Proxy.newProxyInstance(PcmTransportFaultTest.class.getClassLoader(),new Class<?>[]{SourceDataLine.class},(proxy,method,values)->switch(method.getName()){
            case "write"->{writes.incrementAndGet();if(instance==1){entered.countDown();if(!closed.await(2,TimeUnit.SECONDS))throw new AssertionError("Muted output was not closed");yield 0;}yield(Integer)values[2];}
            case "close"->{if(instance==1)closed.countDown();yield null;}
            case "stop","flush"->null;
            default->throw new AssertionError("Unexpected proxy method "+method.getName());
        });})){
            player.load(music);player.play(false);SimulationTest.require(entered.await(2,TimeUnit.SECONDS),"Blocked output fixture not entered");enabled.set(false);player.outputPolicyChanged();long end=System.nanoTime()+1_000_000_000L;while(player.position()==0&&System.nanoTime()<end)Thread.sleep(5);SimulationTest.require(player.position()>0&&player.playing()&&failure.get()==null&&openings.get()==1,"Intentional mute was reported as output failure");checks.add("mute closes a blocked output write and preserves silent playback without a false error");
            enabled.set(true);player.outputPolicyChanged();end=System.nanoTime()+1_000_000_000L;while(openings.get()<2&&System.nanoTime()<end)Thread.sleep(5);player.seek(22050);Thread.sleep(60);SimulationTest.require(openings.get()>=2&&writes.get()>1&&failure.get()==null&&player.playing(),"Unmute or seek failed after intentional line close");checks.add("unmute and seek resume through new software output lines without false failure");
        }
        System.setProperty("lab.testMode","true");Files.writeString(dir.resolve("fault-summary.json"),Json.pretty(Map.of("passed",true,"checks",checks,"physical_output_opened",false,"physical_microphone_opened",false,"model_loaded",false,"fake_lines_only",true,"java_runtime",System.getProperty("java.runtime.version"))));System.out.println("PASS "+checks.size()+" injected transport fault checks, zero physical devices");
    }
}
