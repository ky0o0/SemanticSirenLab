package lab;

import javax.sound.sampled.*;
import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.util.function.*;

/** Offline, causal file simulation using actual scores. Never opens an audio device. */
final class SimulationRender {
    record Result(Path wav,Path report,int windows,int cues,long frames,double attenuation){}
    record Event(long frame,WarningBackend.Score score){}
    static Result run(Path root,Path environment,Path music,WarningState.Config config,byte[] cue,double musicLevel,double cueLevel,BooleanSupplier cancelled,Consumer<String> progress)throws Exception{
        return run(root,environment,music,config,cue,musicLevel,cueLevel,cancelled,progress,null);
    }
    static Result run(Path root,Path environment,Path music,WarningState.Config config,byte[] cue,double musicLevel,double cueLevel,BooleanSupplier cancelled,Consumer<String> progress,DetectorService models)throws Exception{
        if(musicLevel<=0)throw new IllegalArgumentException("Music volume must be above zero for reference-level export");
        Path directory=root.resolve(".runtime/simulations").resolve(UUID.randomUUID().toString());Files.createDirectories(directory);
        ArrayList<Event> events=new ArrayList<>();long realFrames,total=0;
        progress.accept(Ui.t("sim.loading"));
        try{
        try(AudioInputStream source=PcmTransport.open(environment);WarningBackend backend=new WarningBackend(root,cancelled,true,models)){
            realFrames=source.getFrameLength();long end=realFrames<=WarningBackend.WINDOW?WarningBackend.WINDOW:WarningBackend.WINDOW+((realFrames-WarningBackend.WINDOW+WarningBackend.HOP-1)/WarningBackend.HOP)*WarningBackend.HOP;
            byte[] pcm=new byte[882*4];float[] stereo=new float[882*2];
            while(total<end){check(cancelled);int n=(int)Math.min(882,end-total),real=(int)Math.min(n,Math.max(0,realFrames-total));Arrays.fill(stereo,0);if(real>0){int used=0;while(used<real*4){int count=source.read(pcm,used,real*4-used);if(count<=0)throw new EOFException("Incomplete environment PCM");used+=count;}AudioEngine.decodeInto(pcm,2,real,stereo,0);}
                long before=backend.offered();backend.offer(stereo,0,n,total);total+=n;
                if(backend.offered()>before){long deadline=System.nanoTime()+6_000_000_000L;WarningBackend.Score score=null;while((score=backend.pollResult())==null){check(cancelled);if(backend.error()!=null)throw new IOException(backend.error());if(System.nanoTime()>deadline)throw new IOException("Render detector timeout");Thread.sleep(2);}
                    if(score.skippedWindows()!=0)throw new IOException("Render dropped a context");
                    long frame=score.inputEndFrame()+Math.round(score.softwareWindowMs()*44.1);if(!events.isEmpty())frame=Math.max(frame,events.get(events.size()-1).frame());events.add(new Event(frame,score));progress.accept(Ui.t("sim.detected")+" "+events.size());
                }
            }
            if(backend.offered()!=events.size()||backend.skipped()!=0)throw new IOException("Incomplete score evidence");
        }
            Result result=mix(directory,environment,music,realFrames,events,config,cue,musicLevel,cueLevel,cancelled);
            Files.writeString(directory.resolve("scores.csv"),scores(events));Path pointer=directory.getParent().resolve("last-result.txt"),temp=directory.getParent().resolve("last-result.partial");Files.writeString(temp,directory.getFileName().toString());Files.move(temp,pointer,StandardCopyOption.REPLACE_EXISTING);progress.accept(Ui.t("sim.ready"));return result;
        }catch(Exception failure){Files.writeString(directory.resolve("failure.txt"),Ui.publicText(failure.toString()));throw failure;}
    }
    static Result mix(Path directory,Path environment,Path music,long realFrames,List<Event> events,WarningState.Config config,byte[] cue,double musicLevel,double cueLevel,BooleanSupplier cancelled)throws Exception{
        if(musicLevel<=0||!Double.isFinite(musicLevel)||!Double.isFinite(cueLevel)||cue.length%4!=0)throw new IllegalArgumentException("Invalid render levels or cue");
        try(AudioInputStream in=PcmTransport.open(environment)){if(realFrames<=0||in.getFrameLength()!=realFrames)throw new IOException("Environment duration does not match prepared audio");}
        // The environment defines the experiment. Neither a long music file, a
        // late/padded model result, a cue nor restoration may extend its timeline.
        long length=realFrames,release=realFrames;
        Files.createDirectories(directory);Path result=directory.resolve("result.wav"),partial=directory.resolve("result.partial");
        if(Files.exists(result)||Files.exists(partial))throw new FileAlreadyExistsException("Preserve earlier render");
        double peak=pass(music,null,length,release,events,config,cue,cueLevel/musicLevel,1,cancelled,null,null,null);
        double attenuation=peak>.98?.98/peak:1;ArrayList<Long> cues=new ArrayList<>();
        Path gainPartial=directory.resolve("gain.partial"),gainFile=directory.resolve("gain.f32be"),activePartial=directory.resolve("warning-active.partial"),activeFile=directory.resolve("warning-active.u8");
        for(Path artifact:List.of(gainPartial,gainFile,activePartial,activeFile))if(Files.exists(artifact))throw new FileAlreadyExistsException("Preserve earlier control evidence");
        try(OutputStream out=new BufferedOutputStream(Files.newOutputStream(partial,StandardOpenOption.CREATE_NEW));DataOutputStream control=new DataOutputStream(new BufferedOutputStream(Files.newOutputStream(gainPartial,StandardOpenOption.CREATE_NEW)));OutputStream active=new BufferedOutputStream(Files.newOutputStream(activePartial,StandardOpenOption.CREATE_NEW))){header(out,length);pass(music,out,length,release,events,config,cue,cueLevel/musicLevel,attenuation,cancelled,cues,control,active);}
        catch(Exception e){Files.deleteIfExists(partial);Files.deleteIfExists(gainPartial);Files.deleteIfExists(activePartial);throw e;}
        Files.move(partial,result);Files.move(gainPartial,gainFile);Files.move(activePartial,activeFile);
        try(OutputStream selected=new BufferedOutputStream(Files.newOutputStream(directory.resolve("selected-cue.wav")))){header(selected,cue.length/4);selected.write(cue);}
        Map<String,Object> report=new LinkedHashMap<>();report.put("kind","AI-driven synthetic music/cue render; not a physical recording");report.put("backend",DetectorBackend.label());report.put("windows",events.size());report.put("cues",cues.size());report.put("cue_frames",cues);report.put("environment_frames",realFrames);report.put("output_frames",length);report.put("sample_rate",44100);report.put("channels",2);report.put("master_attenuation",attenuation);report.put("music_reference_level",1);report.put("cue_to_music_level_ratio",cueLevel/musicLevel);report.put("environment_mixed_into_output",false);report.put("settings",Map.of("siren",config.sirenThreshold(),"horn",config.hornThreshold(),"confirm",config.confirmWindows(),"hold",config.holdSeconds(),"cooldown",config.cooldownSeconds(),"duck",config.duckRatio(),"restore",config.restoreSeconds()));report.put("microphone_opened",false);report.put("playback_opened",false);report.put("music_sha256",sha(music));report.put("environment_sha256",sha(environment));report.put("accuracy_claimed",false);
        report.put("duration_policy","environment-exact-v1");report.put("warning_active_sha256",sha(activeFile));report.put("warning_intervals",activeIntervals(activeFile,length));report.put("timeline","Context end plus measured model/IPC software-window time; no GUI/device/acoustic delay. All saved scores retained, including artificial final context. Output ends at exact environment EOF; truncate longer music and cue/restore tails, loop shorter music. Late decisions do not trigger output.");
        Path reportPath=directory.resolve("render.json");Files.writeString(reportPath,Json.pretty(report));return new Result(result,reportPath,events.size(),cues.size(),length,attenuation);
    }
    private static double pass(Path music,OutputStream out,long length,long release,List<Event> events,WarningState.Config config,byte[] cue,double cueRatio,double attenuation,BooleanSupplier cancelled,List<Long> cueFrames,DataOutputStream envelope,OutputStream active)throws Exception{
        WarningState state=new WarningState(config);int index=0;boolean released=false,empty=true;long cueStart=-1;double peak=0;AudioInputStream input=PcmTransport.open(music);byte[] pcm=new byte[882*4],rendered=new byte[882*4];
        try{for(long base=0;base<length;base+=882){check(cancelled);int n=(int)Math.min(882,length-base),used=0;while(used<n*4){check(cancelled);int got=input.read(pcm,used,n*4-used);if(got<0){if(empty)throw new EOFException("Music became empty");input.close();input=PcmTransport.open(music);empty=true;continue;}if(got==0)throw new IOException("Zero music read");empty=false;used+=got;}
                for(int i=0;i<n;i++){long frame=base+i,ms=Math.round(frame*1000./44100);
                    while(index<events.size()&&events.get(index).frame()<=frame){Event event=events.get(index++);WarningState.Decision decision=state.observe(event.score().siren(),event.score().horn(),Math.round(event.frame()*1000./44100));if(decision.cue()){cueStart=frame;if(cueFrames!=null)cueFrames.add(frame);}}
                    if(!released&&frame>=release){state.end(ms);released=true;}
                    double factor=state.factor(ms);if(envelope!=null)envelope.writeFloat((float)factor);if(active!=null)active.write(state.active()?1:0);long cueOffset=cueStart<0?-1:(frame-cueStart)*4;
                    for(int channel=0;channel<2;channel++){int offset=i*4+channel*2;short sample=(short)((pcm[offset]&255)|(pcm[offset+1]<<8));double value=sample/32768.*factor;if(cueOffset>=0&&cueOffset+channel*2+1<cue.length){int j=(int)cueOffset+channel*2;value+=(short)((cue[j]&255)|(cue[j+1]<<8))/32768.*cueRatio;}peak=Math.max(peak,Math.abs(value));int quantized=(int)Math.round(Math.max(-1,Math.min(32767/32768.,value*attenuation))*32768);rendered[offset]=(byte)quantized;rendered[offset+1]=(byte)(quantized>>8);}
                }if(out!=null)out.write(rendered,0,n*4);
            }}finally{input.close();}return peak;
    }
    private static List<List<Long>> activeIntervals(Path file,long frames)throws IOException{List<List<Long>> result=new ArrayList<>();long at=0,start=-1;try(InputStream in=new BufferedInputStream(Files.newInputStream(file))){int value;while((value=in.read())>=0){if(value>1)throw new IOException("Invalid warning active mask");if(value==1&&start<0)start=at;if(value==0&&start>=0){result.add(List.of(start,at));start=-1;}at++;}}if(at!=frames)throw new IOException("Warning active mask length mismatch");if(start>=0)result.add(List.of(start,at));return List.copyOf(result);}
    private static String scores(List<Event> events){StringBuilder csv=new StringBuilder("context_end_frame,decision_frame,siren_score,horn_score,model_ms,software_window_ms,cpu_one_core_pct,rss_bytes,skipped_windows\n");for(Event e:events){var s=e.score();csv.append(String.format(Locale.ROOT,"%d,%d,%.9f,%.9f,%.6f,%.6f,%.5f,%.0f,%d%n",s.inputEndFrame(),e.frame(),s.siren(),s.horn(),s.modelMs(),s.softwareWindowMs(),s.cpuPercent(),s.rssBytes(),s.skippedWindows()));}return csv.toString();}
    static Path latest(Path root)throws IOException{Path base=root.resolve(".runtime/simulations"),pointer=base.resolve("last-result.txt");if(!Files.isRegularFile(pointer)||Files.size(pointer)>64)return null;String id=Files.readString(pointer).trim();if(!id.matches("[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"))return null;Path file=base.resolve(id).resolve("result.wav");return Files.isRegularFile(file)&&file.toRealPath().startsWith(base.toRealPath())&&Files.isRegularFile(file.resolveSibling("render.json"))?file:null;}
    private static void header(OutputStream out,long frames)throws IOException{long bytes=frames*4;if(bytes>0xffff_ffffL-36)throw new IOException("WAV too long");out.write("RIFF".getBytes(java.nio.charset.StandardCharsets.US_ASCII));le(out,bytes+36,4);out.write("WAVEfmt ".getBytes(java.nio.charset.StandardCharsets.US_ASCII));le(out,16,4);le(out,1,2);le(out,2,2);le(out,44100,4);le(out,176400,4);le(out,4,2);le(out,16,2);out.write("data".getBytes(java.nio.charset.StandardCharsets.US_ASCII));le(out,bytes,4);}
    private static void le(OutputStream out,long value,int bytes)throws IOException{for(int i=0;i<bytes;i++)out.write((int)(value>>(i*8))&255);}
    private static void check(BooleanSupplier cancelled)throws InterruptedException{if(cancelled.getAsBoolean()||Thread.currentThread().isInterrupted())throw new InterruptedException("Render cancelled");}
    private static String sha(Path path)throws Exception{var digest=java.security.MessageDigest.getInstance("SHA-256");try(InputStream in=Files.newInputStream(path)){byte[] block=new byte[65536];int n;while((n=in.read(block))>=0)digest.update(block,0,n);}return HexFormat.of().formatHex(digest.digest());}
}
