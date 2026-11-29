package lab;
import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.function.*;

/** File-only DSP after real Java/Python inference; bounded and cancelled with its parent task. */
final class HearingRun {
    record Levels(double environment,double music,double cue){}
    record Ducking(String mode,double marginDb,double floorDb,double minimum){
        Ducking{if(!Set.of("fixed","adaptive").contains(mode)||!Double.isFinite(marginDb)||marginDb<0||marginDb>12||!Double.isFinite(floorDb)||floorDb<0||floorDb>60||!Double.isFinite(minimum)||minimum<0||minimum>.1)throw new IllegalArgumentException("Invalid adaptive music settings");}
        static Ducking fixed(){return new Ducking("fixed",3,20,.005);}
    }
    record Bundle(Path directory,List<Path> files,Map<String,Object> timeline,Map<String,Object> report){
        long frames(){return ((Number)report.get("frames")).longValue();}
    }
    record Interval(long start,long end){}
    static List<Interval> warningIntervals(Bundle bundle)throws IOException{
        List<Interval> result=new ArrayList<>();Object saved=bundle.timeline().get("warning_intervals");long previous=0;
        if(saved instanceof List<?> list){for(Object item:list){if(!(item instanceof List<?> pair)||pair.size()!=2||!(pair.get(0) instanceof Number a)||!(pair.get(1) instanceof Number b))throw new IOException("Invalid warning interval");long start=a.longValue(),end=b.longValue();if(start<previous||end<=start||end>bundle.frames())throw new IOException("Invalid warning interval range");result.add(new Interval(start,end));previous=end;}return List.copyOf(result);}
        // Legacy reports have only observed gain bins. Preserve those recorded
        // duck/restore bands, without inventing sample-accurate warning states.
        List<?> gains=(List<?>)bundle.timeline().get("gain_mean");long start=-1;for(int i=0;i<gains.size();i++){boolean low=((Number)gains.get(i)).doubleValue()<.999;if(low&&start<0)start=i*11025L;if(!low&&start>=0){result.add(new Interval(start,Math.min(bundle.frames(),i*11025L)));start=-1;}}if(start>=0)result.add(new Interval(start,bundle.frames()));return List.copyOf(result);
    }
    static Bundle calculate(Path root,SimulationRender.Result render,Path environment,Path music,Levels levels,BooleanSupplier cancelled,Consumer<String> progress)throws Exception{
        return calculate(root,render,environment,music,levels,Ducking.fixed(),cancelled,progress);
    }
    static Bundle calculate(Path root,SimulationRender.Result render,Path environment,Path music,Levels levels,Ducking ducking,BooleanSupplier cancelled,Consumer<String> progress)throws Exception{
        return calculate(root,render,environment,music,levels,ducking,cancelled,progress,true);
    }
    static Bundle calculate(Path root,SimulationRender.Result render,Path environment,Path music,Levels levels,Ducking ducking,BooleanSupplier cancelled,Consumer<String> progress,boolean remember)throws Exception{
        Path folder=render.report().getParent();progress.accept(Ui.t("hear.calculating"));
        Process process=new ProcessBuilder(root.resolve(".venv-yamnet/Scripts/python.exe").toString(),"-X","utf8",root.resolve("backend/hearing_simulation.py").toString(),folder.toString(),environment.toString(),music.toString(),root.resolve("config/xm6-isolation.json").toString(),"--environment-spl",Double.toString(levels.environment()),"--music-spl",Double.toString(levels.music()),"--cue-spl",Double.toString(levels.cue()),"--duck-mode",ducking.mode(),"--adaptive-margin-db",Double.toString(ducking.marginDb()),"--adaptive-floor-db-spl",Double.toString(ducking.floorDb()),"--adaptive-minimum",Double.toString(ducking.minimum())).directory(root.toFile()).redirectErrorStream(true).start();
        ScheduledExecutorService watchdog=Executors.newSingleThreadScheduledExecutor(r->{Thread t=new Thread(r,"hearing-dsp-watchdog");t.setDaemon(true);return t;});long deadline=System.nanoTime()+TimeUnit.MINUTES.toNanos(5);
        watchdog.scheduleAtFixedRate(()->{if(cancelled.getAsBoolean()||System.nanoTime()>deadline){process.descendants().forEach(ProcessHandle::destroyForcibly);process.destroyForcibly();}},50,50,TimeUnit.MILLISECONDS);
        try{StringBuilder messages=new StringBuilder();try(BufferedReader reader=process.inputReader()){String line;while((line=reader.readLine())!=null){if(messages.length()<16000)messages.append(line).append('\n');}}int code=process.waitFor();if(cancelled.getAsBoolean())throw new InterruptedException(Ui.t("sim.cancelled"));if(code!=0)throw new IOException(Ui.publicText(messages.toString()));Bundle bundle=read(folder);if(cancelled.getAsBoolean())throw new InterruptedException(Ui.t("sim.cancelled"));if(remember)Files.writeString(folder.getParent().resolve("last-hearing.txt"),folder.getFileName().toString());return bundle;}
        finally{watchdog.shutdownNow();if(process.isAlive()){process.descendants().forEach(ProcessHandle::destroyForcibly);process.destroyForcibly();}}
    }
    @SuppressWarnings("unchecked") static Bundle read(Path folder)throws Exception{
        Path reportFile=folder.resolve("hearing.json"),timelineFile=folder.resolve("hearing-timeline.json");if(Files.size(reportFile)>100000||Files.size(timelineFile)>5000000)throw new IOException("Hearing report too large");Map<String,Object> report=(Map<String,Object>)Json.parse(Files.readString(reportFile)),timeline=(Map<String,Object>)Json.parse(Files.readString(timelineFile));
        if(!Boolean.TRUE.equals(report.get("complete"))||((Number)report.get("rate")).intValue()!=44100||!Objects.equals(report.get("frames"),timeline.get("frames")))throw new IOException("Incomplete hearing evidence");
        List<Path> files=new ArrayList<>();for(String name:List.of("01-open.wav","02-passive.wav","03-anc.wav","04-anc_music.wav","05-anc_music_ai.wav")){Path file=folder.resolve(name);try(var in=PcmTransport.open(file)){if(in.getFrameLength()!=((Number)report.get("frames")).longValue())throw new IOException("Hearing mode length mismatch");}files.add(file);}return new Bundle(folder,List.copyOf(files),timeline,report);
    }
    static Path latest(Path root)throws IOException{Path base=root.resolve(".runtime/simulations"),file=base.resolve("last-hearing.txt");if(!Files.isRegularFile(file)||Files.size(file)>64)return null;String id=Files.readString(file).trim();if(!id.matches("[a-f0-9-]{36}"))return null;Path result=base.resolve(id);return Files.isRegularFile(result.resolve("hearing.json"))&&result.toRealPath().startsWith(base.toRealPath())?result:null;}
}
