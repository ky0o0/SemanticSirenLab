package lab;
import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.function.*;

/** File-only DSP after real Java/Python inference; bounded and cancelled with its parent task. */
final class HearingRun {
    record Levels(double environment,double music,double cue){}
    record Bundle(Path directory,List<Path> files,Map<String,Object> timeline,Map<String,Object> report){
        long frames(){return ((Number)report.get("frames")).longValue();}
    }
    static Bundle calculate(Path root,SimulationRender.Result render,Path environment,Path music,Levels levels,BooleanSupplier cancelled,Consumer<String> progress)throws Exception{
        Path folder=render.report().getParent();progress.accept(Ui.t("hear.calculating"));
        Process process=new ProcessBuilder(root.resolve(".venv-yamnet/Scripts/python.exe").toString(),"-X","utf8",root.resolve("backend/hearing_simulation.py").toString(),folder.toString(),environment.toString(),music.toString(),root.resolve("config/xm6-isolation.json").toString(),"--environment-spl",Double.toString(levels.environment()),"--music-spl",Double.toString(levels.music()),"--cue-spl",Double.toString(levels.cue())).directory(root.toFile()).redirectErrorStream(true).start();
        ScheduledExecutorService watchdog=Executors.newSingleThreadScheduledExecutor(r->{Thread t=new Thread(r,"hearing-dsp-watchdog");t.setDaemon(true);return t;});long deadline=System.nanoTime()+TimeUnit.MINUTES.toNanos(5);
        watchdog.scheduleAtFixedRate(()->{if(cancelled.getAsBoolean()||System.nanoTime()>deadline){process.descendants().forEach(ProcessHandle::destroyForcibly);process.destroyForcibly();}},50,50,TimeUnit.MILLISECONDS);
        try{StringBuilder messages=new StringBuilder();try(BufferedReader reader=process.inputReader()){String line;while((line=reader.readLine())!=null){if(messages.length()<16000)messages.append(line).append('\n');}}int code=process.waitFor();if(cancelled.getAsBoolean())throw new InterruptedException(Ui.t("sim.cancelled"));if(code!=0)throw new IOException(Ui.publicText(messages.toString()));Bundle bundle=read(folder);if(cancelled.getAsBoolean())throw new InterruptedException(Ui.t("sim.cancelled"));Files.writeString(folder.getParent().resolve("last-hearing.txt"),folder.getFileName().toString());return bundle;}
        finally{watchdog.shutdownNow();if(process.isAlive()){process.descendants().forEach(ProcessHandle::destroyForcibly);process.destroyForcibly();}}
    }
    @SuppressWarnings("unchecked") static Bundle read(Path folder)throws Exception{
        Path reportFile=folder.resolve("hearing.json"),timelineFile=folder.resolve("hearing-timeline.json");if(Files.size(reportFile)>100000||Files.size(timelineFile)>5000000)throw new IOException("Hearing report too large");Map<String,Object> report=(Map<String,Object>)Json.parse(Files.readString(reportFile)),timeline=(Map<String,Object>)Json.parse(Files.readString(timelineFile));
        if(!Boolean.TRUE.equals(report.get("complete"))||((Number)report.get("rate")).intValue()!=44100||!Objects.equals(report.get("frames"),timeline.get("frames")))throw new IOException("Incomplete hearing evidence");
        List<Path> files=new ArrayList<>();for(String name:List.of("01-open.wav","02-passive.wav","03-anc.wav","04-anc_music.wav","05-anc_music_ai.wav")){Path file=folder.resolve(name);try(var in=PcmTransport.open(file)){if(in.getFrameLength()!=((Number)report.get("frames")).longValue())throw new IOException("Hearing mode length mismatch");}files.add(file);}return new Bundle(folder,List.copyOf(files),timeline,report);
    }
    static Path latest(Path root)throws IOException{Path base=root.resolve(".runtime/simulations"),file=base.resolve("last-hearing.txt");if(!Files.isRegularFile(file)||Files.size(file)>64)return null;String id=Files.readString(file).trim();if(!id.matches("[a-f0-9-]{36}"))return null;Path result=base.resolve(id);return Files.isRegularFile(result.resolve("hearing.json"))&&result.toRealPath().startsWith(base.toRealPath())?result:null;}
}
