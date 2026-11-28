package lab;
import java.io.*;
import java.nio.file.*;
import java.time.*;
import java.util.*;
import java.lang.management.*;
import java.util.concurrent.locks.LockSupport;
import javax.sound.sampled.*;

/** 固定大小的实录循环缓冲，真正Java/Python IPC；不打开任何音频设备。 */
final class Benchmark {
    static void run(Path root,double seconds,int threads,int frames,Path destination) throws Exception {
        run(root,seconds,threads,frames,destination,null);
    }
    static void run(Path root,double seconds,int threads,int frames,Path destination,Path selectedSource) throws Exception {
        if(seconds<=0 || seconds>7200)throw new IllegalArgumentException("Invalid duration");
        Files.createDirectories(destination);
        Path source=selectedSource==null?root.resolve("experiments/japan-baseline-t2/original_channels/input.wav"):selectedSource;
        if(!Files.isRegularFile(source))source=root.resolve("samples/esc50-siren.wav");
        float[] recording;
        try(AudioInputStream original=AudioSystem.getAudioInputStream(source.toFile());AudioInputStream pcm=AudioSystem.getAudioInputStream(AudioEngine.STEREO,original)){
            recording=AudioEngine.decode(pcm.readAllBytes(),2);
        }
        int count=(int)Math.ceil(seconds*44100/frames),sampleCount=recording.length/2;
        double[] modelTimes=new double[count],ipcTimes=new double[count];float[] window=new float[(frames+64)*2];
        var os=ManagementFactory.getPlatformMXBean(com.sun.management.OperatingSystemMXBean.class);
        java.util.concurrent.atomic.AtomicReference<Double> hostLoad=new java.util.concurrent.atomic.AtomicReference<>(Double.NaN);
        var telemetry=java.util.concurrent.Executors.newSingleThreadScheduledExecutor(r->{Thread t=new Thread(r,"host-telemetry");t.setDaemon(true);return t;});
        telemetry.scheduleAtFixedRate(()->hostLoad.set(os.getCpuLoad()),0,1,java.util.concurrent.TimeUnit.SECONDS);
        String.format(Locale.ROOT,"%.6f",1.0);os.getProcessCpuTime();
        int misses=0,lateArrivals=0,overflow=0,completed=0;
        double maxBacklog=0,peakCpu=0,rssStart=0,rssEnd=0,rssMax=0,cpuWeighted=0,cpuSeconds=0,hostCpuWeighted=0;
        long started=0,sampleNs=0,startJavaCpu=0,javaHeapStart=0;
        try(Backend backend=new Backend(root,threads,frames);BufferedWriter text=Files.newBufferedWriter(destination.resolve("blocks.csv"))){
            text.write("block,input_start_frame,model_ms,ipc_ms,deadline_ms,arrival_lateness_ms,backlog_frames,backend_cpu_one_core_pct,backend_rss_bytes,java_cpu_time_ns,java_heap_bytes,elapsed_ms,output_checksum,host_cpu_fraction\n");
            for(int warm=0;warm<20;warm++)backend.process(window);backend.reset();
            started=System.nanoTime();sampleNs=started;startJavaCpu=os.getProcessCpuTime();javaHeapStart=heap();
            for(int i=0;i<count;i++){
                long due=started+(long)((i+1)*frames*1e9/44100.0);
                while(System.nanoTime()<due){if(Thread.currentThread().isInterrupted())throw new InterruptedException();long remaining=due-System.nanoTime();if(remaining>0)LockSupport.parkNanos(remaining);}
                double lateness=Math.max(0,(System.nanoTime()-due)/1e6);double backlog=lateness*44.1;
                maxBacklog=Math.max(maxBacklog,backlog);if(lateness>1)lateArrivals++;if(backlog>frames*6)overflow++;
                for(int j=0;j<frames+64;j++){
                    long at=(long)i*frames+j-32;
                    if(at<0){window[j*2]=0;window[j*2+1]=0;}else{int index=(int)(at%sampleCount)*2;window[j*2]=recording[index];window[j*2+1]=recording[index+1];}
                }
                long t=System.nanoTime();Backend.Result r=backend.process(window);double ms=(System.nanoTime()-t)/1e6;
                modelTimes[i]=r.modelMs();ipcTimes[i]=ms;double budget=frames*1000.0/44100;if(ms>budget)misses++;
                if(i==0)rssStart=r.rssBytes();rssEnd=r.rssBytes();rssMax=Math.max(rssMax,r.rssBytes());peakCpu=Math.max(peakCpu,r.cpuPercent());
                long now=System.nanoTime();double dt=(now-sampleNs)/1e9;cpuWeighted+=r.cpuPercent()*dt;cpuSeconds+=dt;sampleNs=now;
                double checksum=0;for(float v:r.audio()){if(!Float.isFinite(v))throw new IOException("Invalid output");checksum+=v;}
                double host=hostLoad.get();hostCpuWeighted+=(Double.isFinite(host)?Math.max(0,host):0)*dt;
                text.write(String.format(Locale.ROOT,"%d,%d,%.6f,%.6f,%.6f,%.6f,%.3f,%.4f,%.0f,%d,%d,%.6f,%.9f,%.6f%n",i,(long)i*frames,r.modelMs(),ms,budget,lateness,backlog,r.cpuPercent(),r.rssBytes(),os.getProcessCpuTime(),heap(),(now-started)/1e6,checksum,host));
                completed++;if(i%100==0)text.flush();
                if(i%Math.max(1,(int)(30*44100/frames))==0){String progress=String.format(Locale.ROOT,"{\"completed_blocks\":%d,\"total_blocks\":%d,\"elapsed_seconds\":%.3f,\"rss_bytes\":%.0f,\"deadline_misses\":%d}",completed,count,(now-started)/1e9,r.rssBytes(),misses);Files.writeString(destination.resolve("progress.json"),progress);System.out.println(progress);System.out.flush();}
            }
            backend.finish();
        }catch(Exception e){Files.writeString(destination.resolve("failure.txt"),Instant.now()+" "+e+" completed="+completed);throw e;}
        finally{telemetry.shutdownNow();}
        double wall=(System.nanoTime()-started)/1e9,budget=frames*1000.0/44100,sum=Arrays.stream(ipcTimes).sum(),modelSum=Arrays.stream(modelTimes).sum();
        Arrays.sort(modelTimes);Arrays.sort(ipcTimes);Map<String,Object> result=new LinkedHashMap<>();
        result.put("kind","Java-Python paced recorded-audio IPC soak; muted; no physical devices");
        result.put("kmp_blocktime",System.getProperty("lab.kmpBlocktime","inherited runtime value"));
        result.put("requested_seconds",seconds);result.put("wall_seconds",wall);result.put("threads",threads);result.put("block_frames",frames);result.put("deadline_ms",budget);
        result.put("expected_blocks",count);result.put("completed_blocks",completed);result.put("dropped_blocks",count-completed);result.put("protocol_errors",0);result.put("crashes",0);
        result.put("deadline_misses",misses);result.put("late_arrivals_over_1ms",lateArrivals);result.put("simulated_queue_overflow_events",overflow);result.put("max_backlog_ms",maxBacklog/44.1);
        result.put("mean_ms",sum/count);result.put("p50_ms",percentile(ipcTimes,.5));result.put("p95_ms",percentile(ipcTimes,.95));result.put("p99_ms",percentile(ipcTimes,.99));result.put("max_ms",ipcTimes[count-1]);
        result.put("model_mean_ms",modelSum/count);result.put("model_p50_ms",percentile(modelTimes,.5));result.put("model_p95_ms",percentile(modelTimes,.95));result.put("model_p99_ms",percentile(modelTimes,.99));result.put("model_max_ms",modelTimes[count-1]);
        result.put("rtf",sum/(count*budget));result.put("backend_cpu_mean_one_core_pct",cpuWeighted/cpuSeconds);result.put("backend_cpu_peak_half_second_pct",peakCpu);result.put("host_cpu_mean_fraction",hostCpuWeighted/cpuSeconds);
        result.put("backend_rss_start",rssStart);result.put("backend_rss_end",rssEnd);result.put("backend_rss_peak",rssMax);result.put("java_cpu_mean_one_core_pct",(os.getProcessCpuTime()-startJavaCpu)/1e9/wall*100);
        result.put("java_heap_start",javaHeapStart);result.put("java_heap_end",heap());result.put("acoustic_e2e_ms",null);
        String json=Json.stringify(result);Files.writeString(destination.resolve("summary.json"),json);System.out.println(json);
    }
    private static long heap(){return Runtime.getRuntime().totalMemory()-Runtime.getRuntime().freeMemory();}
    static double percentile(double[] sorted,double q){double at=(sorted.length-1)*q;int lo=(int)at,hi=(int)Math.ceil(at);return sorted[lo]+(sorted[hi]-sorted[lo])*(at-lo);}
}
