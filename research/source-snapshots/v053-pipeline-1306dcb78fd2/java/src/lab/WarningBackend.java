package lab;
import java.io.*;
import java.nio.*;
import java.nio.file.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import java.util.function.*;

/** One optional classifier process; 975ms input context, ~480ms hop, no separated audio. */
final class WarningBackend implements AutoCloseable {
    static final int WINDOW=WarningWindowBuffer.WINDOW,HOP=WarningWindowBuffer.HOP;
    record Score(long inputEndFrame,double modelMs,double resampleMs,double resampleScale,double cpuPercent,double rssBytes,double siren,double horn,long receivedNanos,long skippedWindows,double softwareWindowMs){}
    private record Window(long generation,long endFrame,float[] mono,long queuedNanos){}
    private final Process process;private final DataInputStream input;private final DataOutputStream output;
    private final ScheduledExecutorService watchdog;private final ArrayBlockingQueue<Window> queue=new ArrayBlockingQueue<>(1);
    private final AtomicBoolean closed=new AtomicBoolean();private volatile long deadline;private volatile Score latest;private volatile String error;
    private final WarningWindowBuffer windows=new WarningWindowBuffer();private long generation,skipped,sequence,offered,completed;private boolean enabled=true;
    private final Thread thread;private final ByteBuffer bytes=ByteBuffer.allocate(WINDOW*4).order(ByteOrder.LITTLE_ENDIAN);
    private final ArrayBlockingQueue<Score> results;
    WarningBackend(Path root,BooleanSupplier cancelled)throws Exception{this(root,cancelled,false);}
    WarningBackend(Path root,BooleanSupplier cancelled,boolean retainResults)throws Exception{
        results=retainResults?new ArrayBlockingQueue<>(64):null;
        Path python=root.resolve(DetectorBackend.python());if(!Files.isRegularFile(python))throw new IOException(DetectorBackend.floatLite()?"Optional float LiteRT environment is not ready; default detector preserved":"Run DetectionSetup.cmd for YAMNet warning detection");
        Files.createDirectories(root.resolve("experiments/logs"));
        ProcessBuilder builder=new ProcessBuilder(python.toString(),"-X","utf8","-u",root.resolve(DetectorBackend.worker()).toString());builder.directory(root.toFile());
        builder.environment().put("CUDA_VISIBLE_DEVICES","-1");builder.redirectError(ProcessBuilder.Redirect.appendTo(root.resolve("experiments/logs/classifier.log").toFile()));
        process=builder.start();input=new DataInputStream(new BufferedInputStream(process.getInputStream(),32768));output=new DataOutputStream(new BufferedOutputStream(process.getOutputStream(),262144));
        watchdog=Executors.newSingleThreadScheduledExecutor(r->{Thread t=new Thread(r,"warning-watchdog");t.setDaemon(true);return t;});deadline=System.nanoTime()+TimeUnit.SECONDS.toNanos(60);
        watchdog.scheduleAtFixedRate(()->{if(cancelled.getAsBoolean()||(deadline!=0&&System.nanoTime()>deadline))kill();},25,25,TimeUnit.MILLISECONDS);
        try{if(input.readInt()!=0x59443031||input.readInt()!=WINDOW||input.readInt()!=44100||input.readInt()!=390||input.readInt()!=302)throw new IOException("YD01 detector format mismatch");deadline=0;}
        catch(Exception failure){close();throw failure;}
        thread=new Thread(this::run,"warning-classifier-client");thread.setDaemon(true);thread.start();
    }
    synchronized void enabled(boolean value){if(enabled!=value){enabled=value;generation++;windows.reset();skipped+=queue.size();queue.clear();if(results!=null)results.clear();latest=null;}}
    synchronized void offer(float[] stereo,int offset,int frames){offer(stereo,offset,frames,windows.nextInput());}
    synchronized void offer(float[] stereo,int offset,int frames,long inputStartFrame){
        if(!enabled||closed.get()||error!=null)return;
        windows.offer(stereo,offset,frames,inputStartFrame,window->{
            offered++;Window item=new Window(generation,window.endFrame(),window.mono(),System.nanoTime());if(!queue.offer(item)){if(queue.poll()!=null)skipped++;queue.offer(item);}
        });
    }
    private void run(){
        try{while(!closed.get()){
            Window window=queue.poll(100,TimeUnit.MILLISECONDS);if(window==null)continue;
            synchronized(this){if(window.generation()!=generation||!enabled){skipped++;continue;}}
            long id=sequence++;deadline=System.nanoTime()+TimeUnit.SECONDS.toNanos(5);
            output.writeInt(1);output.writeLong(id);bytes.clear();bytes.asFloatBuffer().put(window.mono());output.write(bytes.array());output.flush();
            if(input.readLong()!=id)throw new IOException("Classifier sequence mismatch");double ms=input.readDouble(),pre=input.readDouble(),scale=input.readDouble(),cpu=input.readDouble(),rss=input.readDouble(),siren=input.readDouble(),horn=input.readDouble();deadline=0;
            for(double number:new double[]{ms,pre,scale,cpu,rss,siren,horn})if(!Double.isFinite(number))throw new IOException("Nonfinite classification result");
            if(scale<=0||scale>1||siren<0||siren>1||horn<0||horn>1)throw new IOException("Classifier score outside sigmoid range");
            long now=System.nanoTime();synchronized(this){completed++;if(window.generation()==generation&&enabled){latest=new Score(window.endFrame(),ms,pre,scale,cpu,rss,siren,horn,now,skipped,(now-window.queuedNanos())/1e6);if(results!=null&&!results.offer(latest))throw new IOException("Completed detector result queue overflow; stopped rather than silently discarding evidence");}}
        }}catch(Exception failure){if(!closed.get()){error=failure.toString();latest=null;kill();}}
    }
    Score latest(){return latest;}Score pollResult(){if(results==null)throw new IllegalStateException("Result retention was not enabled");return results.poll();}String error(){return error;}synchronized long skipped(){return skipped;}synchronized long offered(){return offered;}synchronized long completed(){return completed;}long pid(){return process.pid();}
    private void kill(){process.descendants().forEach(ProcessHandle::destroyForcibly);process.destroyForcibly();}
    @Override public void close(){if(!closed.compareAndSet(false,true))return;watchdog.shutdownNow();kill();try{input.close();}catch(IOException ignored){}try{output.close();}catch(IOException ignored){}queue.clear();}
}
