package lab;
import java.nio.file.*;
import java.util.*;

/** Actual CPU YAMNet through the Live client at a paced 160ms hop, fed seeded low-level noise.
 *  Never opens audio devices. Checks that no window is skipped and results stay 7056 frames apart. */
public final class LiveHopBackendTest {
    public static void main(String[] args)throws Exception{
        Path root=Path.of(args[0]);int seconds=args.length>1?Integer.parseInt(args[1]):20;
        int hop=WarningWindowBuffer.SHORT_HOP,chunk=882;Random random=new Random(141);
        List<Long> ends=new ArrayList<>();List<Double> lag=new ArrayList<>();
        try(WarningBackend backend=new WarningBackend(root,()->false,true,null,hop)){
            if(backend.hop()!=hop)throw new AssertionError("Backend hop not applied");
            float[] block=new float[chunk*2];long frames=(long)seconds*44100,offered=0,origin=System.nanoTime();
            while(offered<frames){
                for(int i=0;i<block.length;i++)block[i]=(float)(random.nextGaussian()*.01);
                long due=origin+offered*1_000_000_000L/44100;long wait=due-System.nanoTime();if(wait>0)Thread.sleep(wait/1_000_000,(int)(wait%1_000_000));
                backend.offer(block,0,chunk,offered);offered+=chunk;
                WarningBackend.Score s;while((s=backend.pollResult())!=null){ends.add(s.inputEndFrame());lag.add((System.nanoTime()-origin)/1e6-s.inputEndFrame()*1000./44100);}
                if(backend.error()!=null)throw new AssertionError(backend.error());
            }
            long until=System.nanoTime()+3_000_000_000L;long expected=(frames-WarningBackend.WINDOW)/hop+1;
            while(ends.size()<expected&&System.nanoTime()<until){WarningBackend.Score s=backend.pollResult();if(s==null){Thread.sleep(10);continue;}ends.add(s.inputEndFrame());lag.add((System.nanoTime()-origin)/1e6-s.inputEndFrame()*1000./44100);}
            int gaps=0;for(int i=1;i<ends.size();i++)if(ends.get(i)-ends.get(i-1)!=hop)gaps++;
            double[] sorted=lag.stream().mapToDouble(Double::doubleValue).sorted().toArray();
            Map<String,Object> report=new LinkedHashMap<>();
            report.put("passed",backend.skipped()==0&&gaps==0&&ends.size()==expected);report.put("hop_frames",hop);report.put("seconds",seconds);
            report.put("expected_windows",expected);report.put("received_windows",ends.size());report.put("skipped",backend.skipped());report.put("endpoint_gaps",gaps);
            report.put("result_lag_p50_ms",sorted.length==0?null:sorted[sorted.length/2]);report.put("result_lag_p95_ms",sorted.length==0?null:sorted[(int)(sorted.length*.95)]);
            report.put("result_lag_max_ms",sorted.length==0?null:sorted[sorted.length-1]);
            report.put("scope","Software result lag after the window's last input frame; seeded digital noise, no microphone, not acoustic latency or accuracy");
            System.out.println(Json.pretty(report));
            if(!Boolean.TRUE.equals(report.get("passed")))throw new AssertionError("Live 160ms delivery lost windows");
        }
    }
}
