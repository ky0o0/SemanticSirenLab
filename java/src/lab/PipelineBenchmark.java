package lab;
import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.lang.management.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import java.util.concurrent.locks.LockSupport;
import javax.sound.sampled.*;

/** New multi-module benchmark. File-driven, muted, no physical sound lines. */
final class PipelineBenchmark {
    @SuppressWarnings("unchecked") static void run(Path root,Path configuration)throws Exception{
        Map<String,Object> cfg=(Map<String,Object>)Json.parse(Files.readString(configuration));
        int frames=((Number)cfg.getOrDefault("frames",832)).intValue(),threads=((Number)cfg.getOrDefault("threads",2)).intValue();double seconds=((Number)cfg.getOrDefault("seconds",30)).doubleValue();
        if(!Set.of(416,832,1664).contains(frames)||threads<1||threads>4||seconds<1||seconds>3600)throw new IllegalArgumentException("Bounded profile/duration required");
        String targets=Objects.toString(cfg.getOrDefault("targets","siren"));boolean bell=Boolean.TRUE.equals(cfg.get("bell")),independent=Boolean.TRUE.equals(cfg.get("independent"));if(!targets.isEmpty())Backend.mask(targets);if(targets.isEmpty()&&!bell)throw new IllegalArgumentException("No active module");
        Path source=Path.of(cfg.get("source").toString());if(!source.isAbsolute())source=root.resolve(source);Path out=Path.of(cfg.get("output").toString());if(!out.isAbsolute())out=root.resolve(out);
        if(Files.exists(out))try(var contents=Files.list(out)){if(contents.findAny().isPresent())throw new IOException("Existing benchmark preserved");}Files.createDirectories(out);
        Files.writeString(out.resolve("configuration.json"),Json.stringify(cfg));Files.writeString(out.resolve("research-policy.json"),Json.stringify(Map.of("public_export_allowed",Boolean.TRUE.equals(cfg.get("public_export_allowed")))));
        float[] recording;try(AudioInputStream original=AudioSystem.getAudioInputStream(source.toFile());AudioInputStream pcm=AudioSystem.getAudioInputStream(AudioEngine.STEREO,original)){if(pcm.getFrameLength()>44100*600L)throw new IOException("Benchmark input exceeds 10 minutes");recording=AudioEngine.decode(pcm.readAllBytes(),2);}
        if(recording.length<4)throw new IOException("Empty input");
        int count=(int)Math.ceil(seconds*44100/frames);float[] window=new float[(frames+64)*2],silence=new float[frames*2];double[] ipc=new double[count],model=new double[count];
        var os=ManagementFactory.getPlatformMXBean(com.sun.management.OperatingSystemMXBean.class);AtomicReference<Double> host=new AtomicReference<>(Double.NaN);
        var telemetry=Executors.newSingleThreadScheduledExecutor(r->{Thread t=new Thread(r,"pipeline-host-load");t.setDaemon(true);return t;});telemetry.scheduleAtFixedRate(()->host.set(os.getCpuLoad()),0,1,TimeUnit.SECONDS);
        long origin=0,javaStart=0,previous=0,lastClassFrame=-1;int completed=0,misses=0,overflows=0;double maxBacklog=0,backendCpuSum=0,backendSeconds=0,hostSum=0,hostSeconds=0,backendRssStart=Double.NaN,backendRssEnd=Double.NaN,backendPeak=0,backendCpuPeak=0,classCpuSum=0,classSeconds=0,classRssStart=Double.NaN,classRssEnd=Double.NaN,classPeak=0,classCpuPeak=0;ArrayList<Double> classTimes=new ArrayList<>();long skipped=0,offered=0,classCompleted=0;
        try(Backend extractor=targets.isEmpty()?null:new Backend(root,threads,frames,()->false,targets,independent);BellBackend classifier=bell?new BellBackend(root,()->false):null;BufferedWriter csv=Files.newBufferedWriter(out.resolve("blocks.csv"))){
            if(extractor!=null){for(int i=0;i<20;i++)extractor.process(window);extractor.reset();}
            csv.write("block,input_start_frame,model_ms,ipc_ms,loop_ms,deadline_ms,arrival_lateness_ms,backlog_frames,backend_cpu_one_core_pct,backend_rss_bytes,classifier_model_ms,classifier_cpu_one_core_pct,classifier_rss_bytes,classifier_input_end_frame,classifier_skipped_windows,host_cpu_fraction,java_heap_bytes,classifier_resample_common_scale\n");
            origin=System.nanoTime();previous=origin;javaStart=os.getProcessCpuTime();
            for(int i=0;i<count;i++){
                long due=origin+(long)(((i+1.0)*frames+32)*1e9/44100);while(System.nanoTime()<due){long remaining=due-System.nanoTime();if(remaining>0)LockSupport.parkNanos(remaining);}
                double late=Math.max(0,(System.nanoTime()-due)/1e6);maxBacklog=Math.max(maxBacklog,late);if(late>frames*6*1000.0/44100)overflows++;
                for(int j=0;j<frames+64;j++){long at=(long)i*frames+j-32;int index=(int)(Math.max(0,at)%(recording.length/2))*2;window[j*2]=at<0?0:recording[index];window[j*2+1]=at<0?0:recording[index+1];}
                long began=System.nanoTime();if(classifier!=null)classifier.offer(window,64,frames,(long)i*frames);long request=System.nanoTime();Backend.Result result=extractor==null?new Backend.Result(silence,Double.NaN,Double.NaN,Double.NaN):extractor.process(window);
                double roundtrip=(System.nanoTime()-request)/1e6,loop=(System.nanoTime()-began)/1e6,budget=frames*1000.0/44100;ipc[i]=roundtrip;model[i]=result.modelMs();if(loop>budget)misses++;
                for(float sample:result.audio())if(!Float.isFinite(sample))throw new IOException("Nonfinite extracted audio");
                long now=System.nanoTime();double dt=(now-previous)/1e9;previous=now;
                if(extractor!=null){backendCpuSum+=result.cpuPercent()*dt;backendSeconds+=dt;if(!Double.isFinite(backendRssStart))backendRssStart=result.rssBytes();backendRssEnd=result.rssBytes();backendPeak=Math.max(backendPeak,result.rssBytes());backendCpuPeak=Math.max(backendCpuPeak,result.cpuPercent());}
                BellBackend.Score score=classifier==null?null:classifier.latest();if(classifier!=null&&classifier.error()!=null)throw new IOException(classifier.error());
                if(score!=null){if(score.inputEndFrame()!=lastClassFrame){classTimes.add(score.modelMs());lastClassFrame=score.inputEndFrame();}classCpuSum+=score.cpuPercent()*dt;classSeconds+=dt;if(!Double.isFinite(classRssStart))classRssStart=score.rssBytes();classRssEnd=score.rssBytes();classPeak=Math.max(classPeak,score.rssBytes());classCpuPeak=Math.max(classCpuPeak,score.cpuPercent());skipped=score.skippedWindows();}
                double h=host.get();if(Double.isFinite(h)){hostSum+=h*dt;hostSeconds+=dt;}
                csv.write(String.format(Locale.ROOT,"%d,%d,%.6f,%.6f,%.6f,%.6f,%.6f,%.3f,%.4f,%.0f,%s,%s,%s,%s,%d,%.6f,%d,%s%n",i,(long)i*frames,result.modelMs(),extractor==null?Double.NaN:roundtrip,loop,budget,late,late*44.1,result.cpuPercent(),result.rssBytes(),score==null?"":Double.toString(score.modelMs()),score==null?"":Double.toString(score.cpuPercent()),score==null?"":Double.toString(score.rssBytes()),score==null?"":Long.toString(score.inputEndFrame()),skipped,h,Runtime.getRuntime().totalMemory()-Runtime.getRuntime().freeMemory(),score==null?"":Double.toString(score.resampleScale())));
                completed++;if(i%100==0)csv.flush();if(i%Math.max(1,(int)(15*44100.0/frames))==0){Files.writeString(out.resolve("progress.json"),Json.stringify(Map.of("completed_blocks",completed,"expected_blocks",count,"elapsed_seconds",(now-origin)/1e9)));}
            }
            if(classifier!=null){long drainUntil=System.nanoTime()+TimeUnit.SECONDS.toNanos(2);while(classifier.completed()+classifier.skipped()<classifier.offered()&&System.nanoTime()<drainUntil){Thread.sleep(5);if(classifier.error()!=null)throw new IOException(classifier.error());}offered=classifier.offered();classCompleted=classifier.completed();skipped=classifier.skipped();}
        }catch(Exception failure){Files.writeString(out.resolve("failure.txt"),failure+" completed="+completed);throw failure;}finally{telemetry.shutdownNow();}
        double wall=(System.nanoTime()-origin)/1e9,budget=frames*1000.0/44100;Arrays.sort(ipc);Arrays.sort(model);Map<String,Object> s=new LinkedHashMap<>();
        s.put("kind","multi-module recorded-file paced benchmark; no physical audio");s.put("profile",cfg.get("profile"));s.put("targets",targets);s.put("independent",independent);s.put("bell_recognition",bell);s.put("seconds",seconds);s.put("wall_seconds",wall);s.put("block_frames",frames);s.put("threads",threads);s.put("expected_blocks",count);s.put("completed_blocks",completed);s.put("dropped_blocks",count-completed);s.put("protocol_errors",0);s.put("crashes",0);s.put("deadline_misses",misses);s.put("deadline_miss_fraction",misses/(double)count);s.put("simulated_queue_overflow_events",overflows);s.put("max_backlog_ms",maxBacklog);s.put("deadline_ms",budget);s.put("algorithm_block_lookahead_ms",(frames+32)*1000.0/44100);
        for(double q:new double[]{.5,.95,.99})s.put("p"+(int)(q*100)+"_ms",targets.isEmpty()?null:Benchmark.percentile(ipc,q));s.put("mean_ms",targets.isEmpty()?null:Arrays.stream(ipc).average().orElseThrow());s.put("max_ms",targets.isEmpty()?null:ipc[count-1]);s.put("model_mean_ms",targets.isEmpty()?null:Arrays.stream(model).average().orElseThrow());s.put("rtf",targets.isEmpty()?null:Arrays.stream(ipc).sum()/(count*budget));
        s.put("backend_cpu_mean_one_core_pct",backendSeconds==0?null:backendCpuSum/backendSeconds);s.put("backend_cpu_peak_half_second_pct",targets.isEmpty()?null:backendCpuPeak);s.put("backend_rss_start",finite(backendRssStart));s.put("backend_rss_end",finite(backendRssEnd));s.put("backend_rss_peak",targets.isEmpty()?null:backendPeak);
        double[] c=classTimes.stream().mapToDouble(Double::doubleValue).sorted().toArray();s.put("classifier_context_ms",bell?975:null);s.put("classifier_windows_measured",c.length);s.put("classifier_windows_offered",bell?offered:null);s.put("classifier_windows_completed",bell?classCompleted:null);s.put("classifier_windows_undrained",bell?offered-classCompleted-skipped:null);s.put("classifier_skipped_windows",bell?skipped:null);s.put("classifier_mean_ms",c.length==0?null:Arrays.stream(c).average().orElseThrow());s.put("classifier_p99_ms",c.length==0?null:Benchmark.percentile(c,.99));s.put("classifier_max_ms",c.length==0?null:c[c.length-1]);s.put("classifier_cpu_mean_one_core_pct",classSeconds==0?null:classCpuSum/classSeconds);s.put("classifier_cpu_peak_pct",c.length==0?null:classCpuPeak);s.put("classifier_rss_start",finite(classRssStart));s.put("classifier_rss_end",finite(classRssEnd));s.put("classifier_rss_peak",c.length==0?null:classPeak);s.put("host_cpu_mean_fraction",hostSeconds==0?null:hostSum/hostSeconds);s.put("java_cpu_mean_one_core_pct",(os.getProcessCpuTime()-javaStart)/1e9/wall*100);s.put("java_version",System.getProperty("java.version"));s.put("acoustic_e2e_ms",null);s.put("physical_audio_opened",false);s.put("power_watts",null);
        Files.writeString(out.resolve("summary.json"),Json.stringify(s));System.out.println(Json.stringify(s));
    }
    private static Object finite(double v){return Double.isFinite(v)?v:null;}
}
