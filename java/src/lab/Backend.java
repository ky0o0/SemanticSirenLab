package lab;
import java.io.*;
import java.nio.*;
import java.nio.file.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
/** 单推理线程使用；返回音频仅在下次process之前有效，需跨块保留时复制。 */
final class Backend implements AutoCloseable {
    private final Process process;
    private final DataInputStream input;
    private final DataOutputStream output;
    private final ScheduledExecutorService watchdog;
    private final AtomicBoolean closed=new AtomicBoolean();
    private volatile long deadlineNanos;
    private long sequence;
    final int frames;
    private final ByteBuffer request,response;
    private final float[] audio;
    record Result(float[] audio,double modelMs,double cpuPercent,double rssBytes) {}
    Backend(Path root,int threads) throws Exception { this(root,threads,416); }
    Backend(Path root,int threads,int frames) throws Exception {this(root,threads,frames,()->false);}
    Backend(Path root,int threads,int frames,java.util.function.BooleanSupplier cancelled) throws Exception {
        if(frames!=416 && frames!=832 && frames!=1664)throw new IllegalArgumentException("Invalid block size");
        this.frames=frames;
        Path python=root.resolve(".venv/Scripts/python.exe");
        if(!Files.isRegularFile(python))throw new IOException("Run Setup.cmd first");
        Files.createDirectories(root.resolve("experiments/logs"));
        ProcessBuilder builder=new ProcessBuilder(python.toString(),"-X","utf8","-u",root.resolve("backend/worker.py").toString(),"--threads",Integer.toString(threads),"--block",Integer.toString(frames));
        // 仅设置这个子进程，避免OpenMP线程在块间空转；不改系统/FRC环境。
        String blocktime=System.getProperty("lab.kmpBlocktime","0");
        if(!blocktime.equals("inherit"))builder.environment().put("KMP_BLOCKTIME",blocktime);
        builder.directory(root.toFile());
        builder.redirectError(ProcessBuilder.Redirect.appendTo(root.resolve("experiments/logs/backend.log").toFile()));
        process=builder.start();
        input=new DataInputStream(new BufferedInputStream(process.getInputStream(),32768));
        output=new DataOutputStream(new BufferedOutputStream(process.getOutputStream(),32768));
        request=ByteBuffer.allocate((frames+64)*8).order(ByteOrder.LITTLE_ENDIAN);
        response=ByteBuffer.allocate(frames*8).order(ByteOrder.LITTLE_ENDIAN);audio=new float[frames*2];
        watchdog=Executors.newSingleThreadScheduledExecutor(r->{Thread t=new Thread(r,"backend-watchdog");t.setDaemon(true);return t;});
        deadlineNanos=System.nanoTime()+TimeUnit.SECONDS.toNanos(30);
        watchdog.scheduleAtFixedRate(()->{long limit=deadlineNanos;if(cancelled.getAsBoolean() || (limit!=0 && System.nanoTime()>limit))process.destroyForcibly();},25,25,TimeUnit.MILLISECONDS);
        try {
            if(input.readInt()!=0x53483032 || input.readInt()!=frames || input.readInt()!=44100)throw new IOException("SH02 protocol/format mismatch");
            deadlineNanos=0;
        } catch(Exception e){close();throw e;}
    }
    Result process(float[] window) throws IOException {
        if(closed.get())throw new IOException("Backend closed");
        if(window.length!=(frames+64)*2)throw new IOException("Wrong audio window length");
        deadlineNanos=System.nanoTime()+TimeUnit.SECONDS.toNanos(2);long id=sequence++;
        try {
            output.writeInt(1);output.writeLong(id);request.clear();request.asFloatBuffer().put(window);
            output.write(request.array());output.flush();
            if(input.readLong()!=id)throw new IOException("Audio sequence lost or reordered");
            double ms=input.readDouble(),cpu=input.readDouble(),rss=input.readDouble();
            if(!Double.isFinite(ms)||ms<0||!Double.isFinite(cpu)||!Double.isFinite(rss))throw new IOException("Invalid backend metrics");
            input.readFully(response.array());response.clear();response.asFloatBuffer().get(audio);
            for(float v:audio)if(!Float.isFinite(v))throw new IOException("Nonfinite model output");
            return new Result(audio,ms,cpu,rss);
        } finally {deadlineNanos=0;}
    }
    void reset() throws IOException {if(closed.get())throw new IOException("Backend closed");output.writeInt(2);output.flush();}
    long pid(){return process.pid();}
    boolean alive(){return process.isAlive();}
    void finish() throws Exception {
        if(!closed.get() && process.isAlive()){output.writeInt(3);output.flush();process.waitFor(2,TimeUnit.SECONDS);}
        close();
    }
    @Override public void close(){
        if(!closed.compareAndSet(false,true))return;
        watchdog.shutdownNow();process.destroyForcibly();
        try{input.close();}catch(IOException ignored){}
        try{output.close();}catch(IOException ignored){}
    }
}
