package lab;
import java.nio.file.*;
import java.util.*;
import java.io.*;
import java.security.*;
/** Bounded, paced official-model stream using a repeated recorded file, always silent. */
final class DetectionStability {
    static void run(Path root,Path source,int seconds)throws Exception{
        if(seconds<1||seconds>3600)throw new IllegalArgumentException("Duration 1..3600 seconds");
        System.setProperty("lab.testMode","true");byte[] pcm=WarningAudio.readPcm(source,600);int sourceFrames=pcm.length/4;
        float[] original=new float[sourceFrames*2];AudioEngine.decodeInto(pcm,2,sourceFrames,original,0);
        Path out=root.resolve("experiments/detection-stability-"+seconds+"s-"+System.currentTimeMillis());Files.createDirectories(out);
        String digest=HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(source)));boolean publicSource=false;
        Map<?,?> manifest=(Map<?,?>)Json.parse(Files.readString(root.resolve("samples/dataset/manifest.json")));for(Object item:(List<?>)manifest.get("clips"))if(digest.equals(((Map<?,?>)item).get("sha256")))publicSource=true;
        Files.writeString(out.resolve("research-policy.json"),Json.pretty(Map.of("public_export_allowed",publicSource,"reason","Only manifest-hash matched source measurements can be exported")));
        List<WarningBackend.Score> rows=new ArrayList<>();long last=-1,total=0,maxLag=0;long initialization=System.nanoTime();double startup;long offered=0,completed=0,skipped=0;
        try(WarningBackend b=new WarningBackend(root,()->false);BufferedWriter csv=Files.newBufferedWriter(out.resolve("windows.csv"))){
            startup=(System.nanoTime()-initialization)/1e9;csv.write("input_end_frame,model_ms,resample_ms,software_window_ms,siren_score,horn_score,cpu_one_core_pct,rss_bytes\n");
            long origin=System.nanoTime();float[] block=new float[882*2];long limit=seconds*44100L;
            while(total<limit){int count=(int)Math.min(882,limit-total);for(int i=0;i<count;i++){int p=(int)((total+i)%sourceFrames);block[i*2]=original[p*2];block[i*2+1]=original[p*2+1];}b.offer(block,0,count,total);total+=count;
                WarningBackend.Score score=b.latest();if(score!=null&&score.inputEndFrame()!=last){last=score.inputEndFrame();rows.add(score);write(csv,score);}
                if(b.error()!=null)throw new IOException(b.error());long due=origin+(long)(total*1e9/44100),wait=due-System.nanoTime();if(wait>0)Thread.sleep(wait/1_000_000,(int)(wait%1_000_000));else maxLag=Math.max(maxLag,-wait);
            }
            long until=System.nanoTime()+3_000_000_000L;while(b.completed()+b.skipped()<b.offered()&&System.nanoTime()<until)Thread.sleep(10);
            WarningBackend.Score score=b.latest();if(score!=null&&score.inputEndFrame()!=last){rows.add(score);write(csv,score);}offered=b.offered();completed=b.completed();skipped=b.skipped();
        }
        if(rows.isEmpty())throw new AssertionError("No actual model outputs");double[] model=rows.stream().mapToDouble(WarningBackend.Score::modelMs).sorted().toArray(),software=rows.stream().mapToDouble(WarningBackend.Score::softwareWindowMs).sorted().toArray();
        Map<String,Object> report=new LinkedHashMap<>();report.put("passed",completed==offered&&skipped==0);report.put("kind","paced repeated-recording artificial stream; not independent recordings");report.put("input_sha256",digest);report.put("duration_seconds",seconds);report.put("input_frames",total);report.put("model_load_warmup_seconds",startup);report.put("context_seconds",42998/44100.);report.put("hop_seconds",.48);report.put("offered",offered);report.put("completed",completed);report.put("skipped",skipped);report.put("observed_result_rows",rows.size());report.put("model_ms",statistics(model));report.put("software_window_ms",statistics(software));report.put("model_over_budget",Arrays.stream(model).filter(x->x>480).count());report.put("model_rtf",Arrays.stream(model).sum()/1000/seconds);report.put("software_window_rtf",Arrays.stream(software).sum()/1000/seconds);report.put("cpu_mean_one_core_pct",rows.stream().mapToDouble(WarningBackend.Score::cpuPercent).average().orElse(0));report.put("cpu_peak_one_core_pct",rows.stream().mapToDouble(WarningBackend.Score::cpuPercent).max().orElse(0));report.put("rss_first",rows.get(0).rssBytes());report.put("rss_last",rows.get(rows.size()-1).rssBytes());report.put("rss_peak",rows.stream().mapToDouble(WarningBackend.Score::rssBytes).max().orElse(0));report.put("maximum_input_schedule_lag_ms",maxLag/1e6);report.put("physical_output_opened",false);report.put("microphone_opened",false);report.put("acoustic_latency","not measured");
        Files.writeString(out.resolve("summary.json"),Json.pretty(report));System.out.println(Json.pretty(report));if(!Boolean.TRUE.equals(report.get("passed")))throw new AssertionError("Stream skipped/incomplete windows; results retained");
    }
    private static Map<String,Object> statistics(double[] x){return Map.of("mean",Arrays.stream(x).average().orElse(0),"p50",quantile(x,.5),"p95",quantile(x,.95),"p99",quantile(x,.99),"max",x[x.length-1]);}
    private static double quantile(double[] x,double p){double i=(x.length-1)*p;int low=(int)i,high=Math.min(x.length-1,low+1);return x[low]+(x[high]-x[low])*(i-low);}
    private static void write(BufferedWriter w,WarningBackend.Score s)throws IOException{w.write(String.format(Locale.ROOT,"%d,%.6f,%.6f,%.6f,%.9f,%.9f,%.5f,%.0f%n",s.inputEndFrame(),s.modelMs(),s.resampleMs(),s.softwareWindowMs(),s.siren(),s.horn(),s.cpuPercent(),s.rssBytes()));w.flush();}
}
