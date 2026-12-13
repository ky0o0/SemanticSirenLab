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
    private final WarningRuntime runtime;private final DetectorService service;private final DetectorService.Lease lease;private final BooleanSupplier cancelled;
    private final ArrayBlockingQueue<Window> queue=new ArrayBlockingQueue<>(1);
    private final AtomicBoolean closed=new AtomicBoolean();private volatile Score latest;private volatile String error;private boolean processing;
    private final WarningWindowBuffer windows;private long generation,skipped,offered,completed;private boolean enabled=true;
    private final Thread thread;private final ArrayBlockingQueue<Score> results;
    WarningBackend(Path root,BooleanSupplier cancelled)throws Exception{this(root,cancelled,false,null);}
    WarningBackend(Path root,BooleanSupplier cancelled,boolean retainResults)throws Exception{this(root,cancelled,retainResults,null);}
    WarningBackend(Path root,BooleanSupplier cancelled,boolean retainResults,DetectorService service)throws Exception{this(root,cancelled,retainResults,service,HOP);}
    WarningBackend(Path root,BooleanSupplier cancelled,boolean retainResults,DetectorService service,int hop)throws Exception{
        windows=new WarningWindowBuffer(hop);this.cancelled=cancelled;this.service=service;results=retainResults?new ArrayBlockingQueue<>(64):null;
        if(service==null){lease=null;runtime=new WarningRuntime(root,cancelled);}else{lease=service.acquire(cancelled);runtime=lease.runtime();}
        thread=new Thread(this::run,"warning-classifier-client");thread.setDaemon(true);thread.start();
    }
    int hop(){return windows.hop();}
    synchronized void enabled(boolean value){if(enabled!=value){enabled=value;generation++;windows.reset();skipped+=queue.size();queue.clear();if(results!=null)results.clear();latest=null;}}
    synchronized void offer(float[] stereo,int offset,int frames){offer(stereo,offset,frames,windows.nextInput());}
    synchronized void offer(float[] stereo,int offset,int frames,long inputStartFrame){
        if(!enabled||closed.get()||error!=null)return;
        windows.offer(stereo,offset,frames,inputStartFrame,window->{
            offered++;Window item=new Window(generation,window.endFrame(),window.mono(),System.nanoTime());if(!queue.offer(item)){if(queue.poll()!=null)skipped++;queue.offer(item);}
        });
    }
    private void run(){
        try{while(!closed.get()&&!cancelled.getAsBoolean()){
            // Worker exit must release the session even while no PCM is queued
            // (initial context collection or cue gating), so explicit retry works.
            if(!runtime.alive())throw new IOException("Classifier process exited while waiting for audio");
            Window window=queue.poll(100,TimeUnit.MILLISECONDS);if(window==null)continue;
            synchronized(this){if(closed.get()||window.generation()!=generation||!enabled){skipped++;continue;}processing=true;}
            WarningRuntime.Prediction p;try{p=runtime.predict(window.mono());}finally{synchronized(this){processing=false;}}long now=System.nanoTime();
            synchronized(this){completed++;if(window.generation()==generation&&enabled&&!closed.get()){latest=new Score(window.endFrame(),p.modelMs(),p.resampleMs(),p.scale(),p.cpu(),p.rss(),p.siren(),p.horn(),now,skipped,(now-window.queuedNanos())/1e6);if(results!=null&&!results.offer(latest))throw new IOException("Completed detector result queue overflow; stopped rather than silently discarding evidence");}}
        }}catch(Exception failure){if(!closed.get()){error=failure.toString();latest=null;runtime.close();}}
        finally{if(service==null)runtime.close();else service.release(lease,error==null&&runtime.alive());}
    }
    Score latest(){return latest;}Score pollResult(){if(results==null)throw new IllegalStateException("Result retention was not enabled");return results.poll();}String error(){return error;}synchronized long skipped(){return skipped;}synchronized long offered(){return offered;}synchronized long completed(){return completed;}long pid(){return runtime.pid();}
    @Override public void close(){synchronized(this){if(!closed.compareAndSet(false,true))return;queue.clear();if(!processing)thread.interrupt();}if(service==null)runtime.close();}
}
