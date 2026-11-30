package lab;
import java.io.*;
import java.nio.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import java.util.function.*;

/** One persistent CPU model process, no audio devices or capture. Exclusive caller owns IPC. */
final class WarningRuntime implements AutoCloseable {
    record Prediction(double modelMs,double resampleMs,double scale,double cpu,double rss,double siren,double horn){}
    private final Process process;private final DataInputStream input;private final DataOutputStream output;
    private final ScheduledExecutorService watchdog;private final AtomicBoolean closed=new AtomicBoolean();private volatile long deadline;private long sequence;private volatile List<ProcessHandle> ownedChildren=List.of();
    private final ByteBuffer bytes=ByteBuffer.allocate(WarningBackend.WINDOW*4).order(ByteOrder.LITTLE_ENDIAN);
    private final double initializeMs;private volatile double ipcWarmMs;
    WarningRuntime(Path root,BooleanSupplier cancelled)throws Exception{this(root,cancelled,null);}
    /** Package-local protocol test seam; the App never supplies a command. */
    WarningRuntime(Path root,BooleanSupplier cancelled,List<String> testCommand)throws Exception{
        long started=System.nanoTime();Path python=root.resolve(DetectorBackend.python());if(testCommand==null&&!Files.isRegularFile(python))throw new IOException("Detection environment missing; run DetectionSetup.cmd");
        Files.createDirectories(root.resolve("experiments/logs"));Path metrics=root.resolve(".runtime/model-startup").toAbsolutePath();Files.createDirectories(metrics);
        ProcessBuilder builder=new ProcessBuilder(testCommand==null?List.of(python.toString(),"-X","utf8","-u",root.resolve(DetectorBackend.worker()).toString()):testCommand);builder.directory(root.toFile());builder.environment().put("CUDA_VISIBLE_DEVICES","-1");builder.environment().putIfAbsent("LAB_STARTUP_METRICS_DIR",metrics.toString());builder.redirectError(ProcessBuilder.Redirect.appendTo(root.resolve("experiments/logs/classifier.log").toFile()));
        process=builder.start();input=new DataInputStream(new BufferedInputStream(process.getInputStream(),32768));output=new DataOutputStream(new BufferedOutputStream(process.getOutputStream(),262144));
        watchdog=Executors.newSingleThreadScheduledExecutor(r->{Thread t=new Thread(r,"persistent-model-watchdog");t.setDaemon(true);return t;});deadline=System.nanoTime()+TimeUnit.SECONDS.toNanos(60);
        watchdog.scheduleAtFixedRate(()->{if(cancelled.getAsBoolean()||deadline!=0&&System.nanoTime()>deadline)close();},25,25,TimeUnit.MILLISECONDS);
        try{if(input.readInt()!=0x59443031||input.readInt()!=WarningBackend.WINDOW||input.readInt()!=44100||input.readInt()!=390||input.readInt()!=302)throw new IOException("YD01 detector format mismatch");ownedChildren=process.descendants().toList();deadline=0;initializeMs=(System.nanoTime()-started)/1e6;}
        catch(Exception failure){close();throw failure;}
    }
    synchronized Prediction predict(float[] mono)throws Exception{
        if(!alive())throw new IOException("Model process unavailable");if(mono.length!=WarningBackend.WINDOW)throw new IllegalArgumentException("Invalid model window");
        long id=sequence++;deadline=System.nanoTime()+TimeUnit.SECONDS.toNanos(5);
        try{output.writeInt(1);output.writeLong(id);bytes.clear();bytes.asFloatBuffer().put(mono);output.write(bytes.array());output.flush();
            if(input.readLong()!=id)throw new IOException("Classifier sequence mismatch");double ms=input.readDouble(),pre=input.readDouble(),scale=input.readDouble(),cpu=input.readDouble(),rss=input.readDouble(),siren=input.readDouble(),horn=input.readDouble();
            for(double value:new double[]{ms,pre,scale,cpu,rss,siren,horn})if(!Double.isFinite(value))throw new IOException("Nonfinite classification result");
            if(scale<=0||scale>1||siren<0||siren>1||horn<0||horn>1)throw new IOException("Invalid classification range");return new Prediction(ms,pre,scale,cpu,rss,siren,horn);
        }catch(Exception failure){close();throw failure;}finally{deadline=0;}
    }
    void warm()throws Exception{long t=System.nanoTime();predict(new float[WarningBackend.WINDOW]);ipcWarmMs=(System.nanoTime()-t)/1e6;}
    boolean alive(){return !closed.get()&&process.isAlive();}long pid(){return process.pid();}double initializeMs(){return initializeMs;}double ipcWarmMs(){return ipcWarmMs;}
    @Override public void close(){if(!closed.compareAndSet(false,true))return;watchdog.shutdownNow();for(ProcessHandle child:ownedChildren)if(child.isAlive())child.destroyForcibly();process.descendants().forEach(ProcessHandle::destroyForcibly);process.destroyForcibly();try{input.close();}catch(IOException ignored){}try{output.close();}catch(IOException ignored){}}
}
