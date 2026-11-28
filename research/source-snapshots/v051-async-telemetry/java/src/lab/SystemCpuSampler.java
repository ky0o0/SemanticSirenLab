package lab;
import java.lang.management.ManagementFactory;
import java.util.*;
import java.util.concurrent.*;
/** Slow native CPU probes must never execute on the audio input clock. */
final class SystemCpuSampler implements AutoCloseable {
    record Sample(long startNanos,long endNanos,double percent){double milliseconds(){return (endNanos-startNanos)/1e6;}}
    private final ScheduledExecutorService executor=Executors.newSingleThreadScheduledExecutor(r->{Thread t=new Thread(r,"system-cpu-telemetry");t.setDaemon(true);return t;});
    private final List<Sample> samples=new ArrayList<>();private boolean started;
    synchronized void start(){if(started)throw new IllegalStateException("Telemetry already started");started=true;executor.scheduleAtFixedRate(()->{long before=System.nanoTime();double value=probe();long after=System.nanoTime();synchronized(samples){samples.add(new Sample(before,after,value));}},1,1,TimeUnit.SECONDS);}
    static double probe(){var os=ManagementFactory.getOperatingSystemMXBean();if(os instanceof com.sun.management.OperatingSystemMXBean measured){double v=measured.getCpuLoad();if(Double.isFinite(v)&&v>=0)return v*100;}return Double.NaN;}
    List<Sample> snapshot(){synchronized(samples){return List.copyOf(samples);}}
    @Override public void close(){executor.shutdownNow();try{executor.awaitTermination(3,TimeUnit.SECONDS);}catch(InterruptedException e){Thread.currentThread().interrupt();}}
}
