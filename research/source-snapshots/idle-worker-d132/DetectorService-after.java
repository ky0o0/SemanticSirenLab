package lab;
import java.nio.file.*;
import java.io.*;
import java.util.concurrent.*;
import java.util.function.*;

/** Window-owned model lifetime, independent of capture/session lifetime. Never opens audio. */
final class DetectorService implements AutoCloseable {
    interface Factory{WarningRuntime create(BooleanSupplier cancelled)throws Exception;}
    record Lease(WarningRuntime runtime,long id){}
    private final Factory factory;private final ExecutorService loader=Executors.newSingleThreadExecutor(r->{Thread t=new Thread(r,"model-preload");t.setDaemon(true);return t;});
    private CompletableFuture<WarningRuntime> future;private volatile WarningRuntime runtime;private volatile boolean closed;private boolean reserved,retryRequested;private long generation;private volatile String state="idle",failure="";private final Thread shutdown;
    DetectorService(Path root){this(stop->new WarningRuntime(root,stop));}
    DetectorService(Factory factory){this.factory=factory;shutdown=new Thread(this::close,"persistent-model-exit");Runtime.getRuntime().addShutdownHook(shutdown);}
    synchronized void preload(){
        if(closed||future!=null&&!(future.isCompletedExceptionally()))return;
        state="loading";failure="";CompletableFuture<WarningRuntime> target=new CompletableFuture<>();future=target;
        loader.execute(()->{WarningRuntime created=null;try{created=factory.create(()->closed);state="warming";created.warm();synchronized(this){if(closed||future!=target){created.close();target.completeExceptionally(new IOException("Model preparation cancelled"));return;}runtime=created;state="ready";target.complete(created);notifyAll();}}
            catch(Exception error){if(created!=null)created.close();synchronized(this){if(future==target){state=closed?"closed":"failed";failure=Ui.publicText(error.toString());}target.completeExceptionally(error);notifyAll();}}});
    }
    Lease acquire(BooleanSupplier cancelled)throws Exception{
        long id;CompletableFuture<WarningRuntime> pending;
        synchronized(this){
            while(reserved&&!closed){if(cancelled.getAsBoolean())throw new InterruptedException("Detection cancelled while model session drains");wait(20);}
            if(closed)throw new IOException("Model service closed");if(runtime!=null&&!runtime.alive()){runtime.close();runtime=null;future=null;state="failed";}
            preload();pending=future;reserved=true;id=++generation;
        }
        try{while(true){if(closed||cancelled.getAsBoolean())throw new InterruptedException("Detection cancelled while model prepares");try{WarningRuntime ready=pending.get(20,TimeUnit.MILLISECONDS);if(!ready.alive())throw new IOException("Prepared model exited");synchronized(this){if(closed||generation!=id||!reserved)throw new IOException("Model session cancelled");state="inuse";return new Lease(ready,id);}}catch(TimeoutException waiting){}}}
        catch(Exception failure){synchronized(this){if(generation==id)reservationFinished();}throw failure;}
    }
    synchronized void release(Lease lease,boolean healthy){
        if(lease==null||lease.id()!=generation)return;
        if(!healthy||!lease.runtime().alive()){lease.runtime().close();runtime=null;future=null;state=closed?"closed":"failed";failure="Model connection interrupted; prepare again";}
        else state=closed?"closed":"ready";reservationFinished();
    }
    /** Caller holds this monitor: both lease return and failed startup drain it. */
    private void reservationFinished(){
        reserved=false;notifyAll();
        if(retryRequested&&!closed){retryRequested=false;retry();}
    }
    synchronized void retry(){
        if(closed)return;
        if(reserved){
            // An explicit click may arrive after the client publishes failure
            // but before its finally block returns the lease. Keep that click;
            // a healthy active/loading model is never queued for replacement.
            if(state.equals("failed")||runtime!=null&&!runtime.alive())retryRequested=true;
            return;
        }
        if(runtime!=null)runtime.close();runtime=null;future=null;preload();
    }
    synchronized String state(){WarningRuntime current=runtime;if(!closed&&current!=null&&!current.alive()){current.close();runtime=null;future=null;state="failed";failure="Model process exited; prepare again";}return state;}
    String failure(){return failure;}boolean ready(){WarningRuntime current=runtime;return current!=null&&current.alive()&&!closed;}long pid(){WarningRuntime current=runtime;return current==null?-1:current.pid();}
    double initializeMs(){WarningRuntime current=runtime;return current==null?Double.NaN:current.initializeMs();}double ipcWarmMs(){WarningRuntime current=runtime;return current==null?Double.NaN:current.ipcWarmMs();}
    @Override public void close(){WarningRuntime current; synchronized(this){if(closed)return;closed=true;retryRequested=false;state="closed";current=runtime;runtime=null;notifyAll();}loader.shutdownNow();if(current!=null)current.close();try{Runtime.getRuntime().removeShutdownHook(shutdown);}catch(IllegalStateException ignored){}}
}
