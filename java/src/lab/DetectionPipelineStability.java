package lab;
import java.nio.file.*;
import java.util.*;
import java.io.*;
import java.security.*;
import java.time.*;
import java.lang.management.ManagementFactory;

/** Paced recording + real warning state + silent PCM music/cues. No GUI/COM/devices. */
final class DetectionPipelineStability {
    private static final int RATE=44100,BLOCK=882;
    static void run(Path root,Path source,int seconds)throws Exception{
        if(seconds<1||seconds>3600)throw new IllegalArgumentException("Duration 1..3600 seconds");
        System.setProperty("lab.testMode","true");
        byte[] pcm=WarningAudio.readPcm(source,600);int sourceFrames=pcm.length/4;
        float[] original=new float[sourceFrames*2];AudioEngine.decodeInto(pcm,2,sourceFrames,original,0);
        Path out=root.resolve("experiments/detection-pipeline-v053-"+seconds+"s-"+System.currentTimeMillis());Files.createDirectories(out);
        String digest=sha(Files.readAllBytes(source));boolean publicSource=false;
        Map<?,?> manifest=(Map<?,?>)Json.parse(Files.readString(root.resolve("samples/dataset/manifest.json")));
        for(Object item:(List<?>)manifest.get("clips"))if(digest.equals(((Map<?,?>)item).get("sha256")))publicSource=true;
        Files.writeString(out.resolve("research-policy.json"),Json.pretty(Map.of("public_export_allowed",publicSource,"reason","Measurements exported only for manifest-hash-matched source recordings")));
        Map<String,Object> provenance=new LinkedHashMap<>();
        Path actualJar=Path.of(DetectionPipelineStability.class.getProtectionDomain().getCodeSource().getLocation().toURI());if(!Files.isRegularFile(actualJar))throw new IOException("Run the benchmark from a JAR");
        provenance.put("build/SemanticSirenLab.jar",sha(Files.readAllBytes(actualJar)));Files.copy(actualJar,out.resolve("measured.jar"));
        for(String name:List.of("backend/detection_worker.py","backend/yamnet_backend.py","backend/litert_detection_worker.py","backend/litert_yamnet.py","backend/preprocessing.py","java/src/lab/DetectorBackend.java","java/src/lab/WarningWindowBuffer.java","java/src/lab/WarningBackend.java","java/src/lab/WarningState.java","java/src/lab/WarningAudio.java","java/src/lab/DetectionEngine.java","java/src/lab/DetectionWindow.java","java/src/lab/SystemCpuSampler.java","java/src/lab/GcTelemetry.java","java/src/lab/DetectionPipelineStability.java")){provenance.put(name,sha(Files.readAllBytes(root.resolve(name))));Path snapshot=out.resolve("source-snapshot").resolve(name);Files.createDirectories(snapshot.getParent());Files.copy(root.resolve(name),snapshot);}
        Files.writeString(out.resolve("provenance.json"),Json.pretty(provenance));
        Map<String,Object> runtimeModel=new LinkedHashMap<>();runtimeModel.put("backend",DetectorBackend.label());runtimeModel.put("worker",DetectorBackend.worker());if(DetectorBackend.floatLite())runtimeModel.put("local_float_model",Json.parse(Files.readString(root.resolve(".runtime/models/yamnet-h5-float.json"))));Files.writeString(out.resolve("model-runtime.json"),Json.pretty(runtimeModel));
        WarningState state=new WarningState(new WarningState.Config(.35,.35,2,1.5,8,.5,2));
        List<WarningBackend.Score> rows=new ArrayList<>();List<Double> lateness=new ArrayList<>(),systemCpu=new ArrayList<>(),cpuProbeCost=new ArrayList<>();
        long total=0,last=-1,ticks=0,alerts=0,offered=0,completed=0,skipped=0;double minMusic=1,maxMusic=1;boolean restored=false;
        double startup=0,wall=0,javaCpu=0;long heapFirst=0,heapLast=0,heapPeak=0;int cues=0,played=0;long musicFrames=0;String failure=null;
        long gcCountBefore=0,gcTimeBefore=0,gcCountAfter=0,gcTimeAfter=0;
        List<GcTelemetry.Event> gcEvents=List.of();long inputOriginUptime=0,inputEndUptime=0;int gcDropped=0,gcMalformed=0;
        long startInitialization=System.nanoTime();
        try(WarningAudio music=new WarningAudio();WarningBackend backend=new WarningBackend(root,()->false);SystemCpuSampler sampler=new SystemCpuSampler();GcTelemetry gcTelemetry=new GcTelemetry();
            BufferedWriter tickCsv=Files.newBufferedWriter(out.resolve("input-clock.csv"));BufferedWriter scores=Files.newBufferedWriter(out.resolve("windows.csv"))){
            startup=(System.nanoTime()-startInitialization)/1e9;music.armed(false);music.music(DetectionWindow.createTestMusic(root),()->state.factor(now()));
            tickCsv.write("input_end_frame,planned_elapsed_ms,actual_elapsed_ms,late_ms,pcm_music_factor,java_heap_bytes,producer_copy_ms,backend_offer_ms,input_handler_ms,previous_post_handler_maintenance_ms\n");
            scores.write("input_end_frame,model_ms,resample_ms,software_window_ms,siren_score,horn_score,cpu_one_core_pct,rss_bytes,warning_active,cue_requested\n");
            float[] block=new float[BLOCK*2];gcCountBefore=gcCount();gcTimeBefore=gcTime();inputOriginUptime=ManagementFactory.getRuntimeMXBean().getUptime();sampler.start();long origin=System.nanoTime(),cpuStart=cpu(),limit=seconds*(long)RATE;heapFirst=heap();double previousMaintenanceMs=0;
            while(total<limit){
                long producerStart=System.nanoTime();
                int count=(int)Math.min(BLOCK,limit-total);
                for(int i=0;i<count;i++){int p=(int)((total+i)%sourceFrames);block[i*2]=original[p*2];block[i*2+1]=original[p*2+1];}
                double producerMs=(System.nanoTime()-producerStart)/1e6;
                long due=origin+(long)((total+count)*1e9/RATE),current;
                while((current=System.nanoTime())<due){long wait=due-current;Thread.sleep(wait/1_000_000,(int)(wait%1_000_000));}
                long arrival=System.nanoTime();double late=Math.max(0,arrival-due)/1e6;lateness.add(late);
                long offerStart=System.nanoTime();backend.offer(block,0,count,total);double offerMs=(System.nanoTime()-offerStart)/1e6;total+=count;ticks++;
                WarningBackend.Score score=backend.latest();
                if(score!=null&&score.inputEndFrame()!=last){last=score.inputEndFrame();rows.add(score);WarningState.Decision d=state.observe(score.siren(),score.horn(),now());if(d.changed()&&d.active())alerts++;if(d.cue())music.cue(WarningAudio.builtinCue(),()->{},()->{});write(scores,score,d);}
                if(backend.error()!=null)throw new IOException(backend.error());
                double factor=music.appliedFactor();if(!Double.isFinite(factor)||factor<.5-1e-6||factor>1+1e-6)throw new AssertionError("Music factor outside baseline envelope");minMusic=Math.min(minMusic,factor);maxMusic=Math.max(maxMusic,factor);heapLast=heap();heapPeak=Math.max(heapPeak,heapLast);
                double handlerMs=(System.nanoTime()-arrival)/1e6;
                long maintenanceStart=System.nanoTime();tickCsv.write(total+","+((due-origin)/1e6)+","+((arrival-origin)/1e6)+","+late+","+factor+","+heapLast+","+producerMs+","+offerMs+","+handlerMs+","+previousMaintenanceMs+"\n");
                if(ticks%50==0){tickCsv.flush();scores.flush();}
                if(ticks%250==0)Files.writeString(out.resolve("status.json"),Json.pretty(Map.of("complete",false,"input_seconds",total/(double)RATE,"completed",backend.completed(),"skipped",backend.skipped(),"java_pid",ProcessHandle.current().pid(),"backend_pid",backend.pid(),"microphone_opened",false,"output_opened",false)));
                previousMaintenanceMs=(System.nanoTime()-maintenanceStart)/1e6;
            }
            inputEndUptime=ManagementFactory.getRuntimeMXBean().getUptime();gcCountAfter=gcCount();gcTimeAfter=gcTime();sampler.close();try(BufferedWriter telemetry=Files.newBufferedWriter(out.resolve("system-cpu.csv"))){telemetry.write("start_elapsed_ms,probe_ms,system_cpu_all_cores_pct\n");for(var sample:sampler.snapshot()){cpuProbeCost.add(sample.milliseconds());if(Double.isFinite(sample.percent()))systemCpu.add(sample.percent());telemetry.write(((sample.startNanos()-origin)/1e6)+","+sample.milliseconds()+","+sample.percent()+"\n");}}
            long until=System.nanoTime()+3_000_000_000L;while(backend.completed()+backend.skipped()<backend.offered()&&System.nanoTime()<until)Thread.sleep(10);
            WarningBackend.Score score=backend.latest();if(score!=null&&score.inputEndFrame()!=last){rows.add(score);WarningState.Decision d=state.observe(score.siren(),score.horn(),now());if(d.changed()&&d.active())alerts++;if(d.cue())music.cue(WarningAudio.builtinCue(),()->{},()->{});write(scores,score,d);}
            offered=backend.offered();completed=backend.completed();skipped=backend.skipped();state.end(now());
            long recoveryUntil=System.nanoTime()+2_600_000_000L;while(System.nanoTime()<recoveryUntil&&Math.abs(music.appliedFactor()-1)>1e-6)Thread.sleep(20);
            restored=Math.abs(music.appliedFactor()-1)<1e-6;wall=(System.nanoTime()-origin)/1e9;javaCpu=(cpu()-cpuStart)/1e9/wall*100;cues=music.cueRequests();played=music.cuePlayed();musicFrames=music.musicFrames();
            gcEvents=gcTelemetry.snapshot();gcDropped=gcTelemetry.dropped();gcMalformed=gcTelemetry.malformed();
            if(backend.error()!=null)throw new IOException(backend.error());
        }catch(Exception|AssertionError e){failure=e.getClass().getSimpleName();}
        try(BufferedWriter gcCsv=Files.newBufferedWriter(out.resolve("gc-events.csv"))){gcCsv.write("start_jvm_uptime_ms,end_jvm_uptime_ms,duration_ms,collector,action,cause\n");for(var event:gcEvents)gcCsv.write(event.startUptimeMs()+","+event.endUptimeMs()+","+event.durationMs()+","+event.collector().replace(',',' ')+","+event.action().replace(',',' ')+","+event.cause().replace(',',' ')+"\n");}
        boolean passed=failure==null&&!rows.isEmpty()&&offered==completed&&skipped==0&&rows.size()==completed&&ticks==seconds*50L&&played==0&&musicFrames>0&&restored&&cues<=alerts;
        Map<String,Object> result=new LinkedHashMap<>();result.put("passed",passed);result.put("failure_type",failure);result.put("scope","headless recorded-input detector + actual warning state + silent PCM music/cues; no GUI/COM/physical devices");result.put("input_kind","artificial loop of one licensed recording; not independent real recordings");result.put("input_sha256",digest);result.put("duration_seconds",seconds);result.put("input_frames",total);result.put("input_ticks",ticks);result.put("model_load_warmup_seconds",startup);result.put("paced_wall_with_restore_seconds",wall);result.put("offered",offered);result.put("completed",completed);result.put("skipped",skipped);result.put("observed_result_rows",rows.size());
        result.put("model_ms",statistics(rows.stream().mapToDouble(WarningBackend.Score::modelMs).toArray()));result.put("software_window_ms",statistics(rows.stream().mapToDouble(WarningBackend.Score::softwareWindowMs).toArray()));result.put("actual_input_wakeup_late_ms",statistics(lateness.stream().mapToDouble(Double::doubleValue).toArray()));result.put("input_ticks_late_over_20ms",lateness.stream().filter(x->x>20).count());result.put("model_over_480ms",rows.stream().filter(x->x.modelMs()>480).count());result.put("model_rtf",rows.stream().mapToDouble(WarningBackend.Score::modelMs).sum()/1000/seconds);result.put("backend_cpu_mean_one_core_pct",rows.stream().mapToDouble(WarningBackend.Score::cpuPercent).average().orElse(0));result.put("backend_cpu_peak_one_core_pct",rows.stream().mapToDouble(WarningBackend.Score::cpuPercent).max().orElse(0));result.put("java_cpu_one_core_pct_including_csv",javaCpu);result.put("java_heap_first",heapFirst);result.put("java_heap_last",heapLast);result.put("java_heap_peak",heapPeak);result.put("backend_rss_first",rows.isEmpty()?0:rows.get(0).rssBytes());result.put("backend_rss_last",rows.isEmpty()?0:rows.get(rows.size()-1).rssBytes());result.put("backend_rss_peak",rows.stream().mapToDouble(WarningBackend.Score::rssBytes).max().orElse(0));result.put("actual_warning_activations",alerts);result.put("silent_cue_requests",cues);result.put("physical_cues_played",played);result.put("music_pcm_frames",musicFrames);result.put("music_factor_min",minMusic);result.put("music_factor_max",maxMusic);result.put("music_restored_after_stop",restored);result.put("physical_microphone_opened",false);result.put("physical_output_opened",false);result.put("semantic_accuracy_or_acoustic_response","not measured");
        result.put("system_cpu_all_cores_pct",statistics(systemCpu.stream().mapToDouble(Double::doubleValue).toArray()));
        result.put("system_cpu_probe_ms",statistics(cpuProbeCost.stream().mapToDouble(Double::doubleValue).toArray()));result.put("telemetry_mode","Native system CPU probe isolated on daemon thread; input lateness includes scheduling and producer work, not pure wake-up delay");result.put("input_clock_deadlines_all_met",lateness.stream().noneMatch(x->x>20));
        result.put("java_runtime",System.getProperty("java.runtime.version"));result.put("java_vm",System.getProperty("java.vm.name"));result.put("java_max_heap_bytes",Runtime.getRuntime().maxMemory());result.put("logical_processors",Runtime.getRuntime().availableProcessors());
        result.put("java_gc_count_during_input",gcCountAfter-gcCountBefore);result.put("java_gc_time_ms_during_input",gcTimeAfter-gcTimeBefore);result.put("gc_scope","JMX aggregate collection count/time across input interval; not per-pause timing or causal attribution");
        result.put("detector_backend",DetectorBackend.label());result.put("input_origin_jvm_uptime_ms",inputOriginUptime);result.put("input_end_jvm_uptime_ms",inputEndUptime);result.put("gc_notification_events",gcEvents.size());result.put("gc_notifications_dropped",gcDropped);result.put("gc_notifications_malformed",gcMalformed);result.put("gc_notification_scope","Post-model-ready registration through music restoration; GC MXBean uptime milliseconds, not exact safepoint or OS scheduling cause. Align to input origin before interpreting overlap.");
        Files.writeString(out.resolve("summary.json"),Json.pretty(result));Files.writeString(out.resolve("status.json"),Json.pretty(Map.of("complete",true,"passed",passed,"input_seconds",total/(double)RATE)));System.out.println(Json.pretty(result));if(!passed)throw new AssertionError("Pipeline stability failed; actual partial data retained");
    }
    private static long now(){return System.nanoTime()/1_000_000;}
    private static long gcCount(){return ManagementFactory.getGarbageCollectorMXBeans().stream().mapToLong(x->Math.max(0,x.getCollectionCount())).sum();}
    private static long gcTime(){return ManagementFactory.getGarbageCollectorMXBeans().stream().mapToLong(x->Math.max(0,x.getCollectionTime())).sum();}
    private static long heap(){Runtime r=Runtime.getRuntime();return r.totalMemory()-r.freeMemory();}
    private static long cpu(){return ProcessHandle.current().info().totalCpuDuration().orElse(Duration.ZERO).toNanos();}
    private static String sha(byte[] bytes)throws Exception{return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(bytes));}
    private static Map<String,Object> statistics(double[] input){if(input.length==0)return Map.of("count",0);double[] x=input.clone();Arrays.sort(x);return Map.of("count",x.length,"mean",Arrays.stream(x).average().orElse(0),"p50",q(x,.5),"p95",q(x,.95),"p99",q(x,.99),"max",x[x.length-1]);}
    private static double q(double[] x,double p){double i=(x.length-1)*p;int low=(int)i;return x[low]+(x[Math.min(x.length-1,low+1)]-x[low])*(i-low);}
    private static void write(BufferedWriter w,WarningBackend.Score s,WarningState.Decision d)throws IOException{w.write(String.format(Locale.ROOT,"%d,%.6f,%.6f,%.6f,%.9f,%.9f,%.5f,%.0f,%b,%b%n",s.inputEndFrame(),s.modelMs(),s.resampleMs(),s.softwareWindowMs(),s.siren(),s.horn(),s.cpuPercent(),s.rssBytes(),d.active(),d.cue()));}
}
