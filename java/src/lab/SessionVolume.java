package lab;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicBoolean;

/** Serialized local Core Audio bridge. Never uses endpoint/system master volume. */
final class SessionVolume implements AutoCloseable {
    record Policy(long startupMs,long requestMs,long exitGraceMs){
        Policy{if(startupMs<=0||requestMs<=0||exitGraceMs<=0)throw new IllegalArgumentException("Positive bridge deadlines required");}
    }
    private volatile Process process;private BufferedReader input;private BufferedWriter output;private long sequence;
    private final ExecutorService io=new ThreadPoolExecutor(1,1,0,TimeUnit.SECONDS,new ArrayBlockingQueue<>(32),r->{Thread t=new Thread(r,"session-volume-io");t.setDaemon(true);return t;});
    private final AtomicBoolean heartbeatPending=new AtomicBoolean();
    private final Set<CompletableFuture<Map<?,?>>> pending=ConcurrentHashMap.newKeySet();
    private final ScheduledExecutorService pulse=Executors.newSingleThreadScheduledExecutor(r->{Thread t=new Thread(r,"session-volume-watchdog");t.setDaemon(true);return t;});
    private final Policy policy;private final Path root;private final Thread exitHook;
    private volatile boolean closed,failed;private boolean cleanupScheduled;private volatile long deadline;
    private volatile CompletableFuture<Map<?,?>> active;
    private volatile String status="Not connected";
    SessionVolume(Path root){this(root,List.of("powershell.exe","-NoProfile","-Mta","-ExecutionPolicy","Bypass","-File",root.resolve("scripts/audio_sessions.ps1").toString(),"-ParentId",""+ProcessHandle.current().pid(),"-Journal",root.resolve(".runtime/detection-volume-journal.json").toString()),new Policy(10000,8000,20000));}
    /** Virtual-pipe tests inject their own helper; production settings stay fixed above. */
    SessionVolume(Path root,List<String> command,Policy policy){
        this.root=root;this.policy=policy;
        exitHook=new Thread(this::finishAtJvmExit,"session-volume-exit");Runtime.getRuntime().addShutdownHook(exitHook);
        pulse.scheduleAtFixedRate(()->{long until=deadline;if(until!=0&&System.nanoTime()>until)failService(new IOException("Session bridge response deadline exceeded"));},50,50,TimeUnit.MILLISECONDS);
        pulse.scheduleAtFixedRate(()->{if(!closed&&!failed&&heartbeatPending.compareAndSet(false,true))request(Map.of("cmd","heartbeat")).whenComplete((r,e)->heartbeatPending.set(false));},1,1,TimeUnit.SECONDS);
        io.submit(()->{
            if(closed||failed)return;deadline=System.nanoTime()+TimeUnit.MILLISECONDS.toNanos(policy.startupMs());
            try{
                Files.createDirectories(root.resolve(".runtime"));ProcessBuilder b=new ProcessBuilder(command).directory(root.toFile());
                b.redirectError(ProcessBuilder.Redirect.appendTo(root.resolve(".runtime/session-volume-errors.log").toFile()));process=b.start();
                input=new BufferedReader(new InputStreamReader(process.getInputStream(),StandardCharsets.UTF_8));output=new BufferedWriter(new OutputStreamWriter(process.getOutputStream(),StandardCharsets.UTF_8));
                if(closed||failed)return;
                Object hello=Json.parse(readLine());if(!(hello instanceof Map<?,?> m)||!Boolean.TRUE.equals(m.get("ready")))throw new IOException("Core Audio handshake failed");
                if(!closed&&!failed)status="Core Audio session API ready";
            }catch(Exception e){failService(e);}finally{deadline=0;}
        });
    }
    CompletableFuture<Map<?,?>> request(Map<String,Object> command){
        CompletableFuture<Map<?,?>> result=new CompletableFuture<>();if(closed||failed){result.completeExceptionally(new IOException(status));return result;}
        long until=System.nanoTime()+TimeUnit.MILLISECONDS.toNanos(policy.requestMs());pending.add(result);
        result.whenComplete((r,e)->{pending.remove(result);if(e instanceof TimeoutException timeout&&active==result)failService(timeout);});
        try{io.submit(()->{
            if(result.isDone())return;
            if(closed||failed||System.nanoTime()>until){result.completeExceptionally(new IOException("Session request expired or controller closed"));return;}
            active=result;deadline=until;
            try{
                if(process==null||!process.isAlive()||output==null)throw new IOException("Session service stopped");
                Map<String,Object> c=new LinkedHashMap<>(command);long id=++sequence;c.put("seq",id);output.write(Json.stringify(c));output.newLine();output.flush();
                Object parsed=Json.parse(readLine());
                if(!(parsed instanceof Map<?,?> m)||!(m.get("seq")instanceof Number n)||n.longValue()!=id)throw new IOException("Session response sequence mismatch");
                if(!Boolean.TRUE.equals(m.get("ok"))){result.completeExceptionally(new IOException("Session command rejected"));return;}
                if(!(m.get("result") instanceof Map<?,?> reply))throw new IOException("Invalid session response");result.complete(reply);
            }catch(Exception e){result.completeExceptionally(e);failService(e);}finally{active=null;deadline=0;}
        });}catch(RejectedExecutionException e){result.completeExceptionally(new IOException("Session command queue full or closed"));}
        return result.orTimeout(policy.requestMs(),TimeUnit.MILLISECONDS);
    }
    private String readLine()throws IOException{
        StringBuilder text=new StringBuilder();int c;while((c=input.read())!=-1){if(c=='\n')return text.toString();if(text.length()>=65536)throw new IOException("Session response too large");if(c!='\r')text.append((char)c);}throw new EOFException("Session service stopped");
    }
    private synchronized void failService(Exception failure){
        if(failed)return;failed=true;status="Session API unavailable; use built-in player: "+(failure instanceof TimeoutException?"Session bridge request deadline exceeded":Objects.toString(failure.getMessage(),"bridge failure"));
        for(var request:pending)request.completeExceptionally(new IOException(status));io.shutdownNow();scheduleCleanup();
    }
    private synchronized void scheduleCleanup(){
        if(cleanupScheduled)return;cleanupScheduled=true;
        // Stop heartbeats so native 5s restoration and 15s exit watchdogs can run.
        // Production termination waits 20s. A truly hung COM call can still need
        // private journal recovery at next startup; restoration is not guaranteed.
        pulse.schedule(()->{terminateOwned();io.shutdownNow();try{Runtime.getRuntime().removeShutdownHook(exitHook);}catch(IllegalStateException ignored){}},policy.exitGraceMs(),TimeUnit.MILLISECONDS);pulse.shutdown();
    }
    private void terminateOwned(){Process child=process;if(child!=null&&child.isAlive()){
            status="Session helper did not exit; saved journal recovery may be required";
            try{Files.writeString(root.resolve(".runtime/session-volume-errors.log"),"\nSession bridge exceeded graceful exit deadline; next startup must inspect its saved volume journal.\n",StandardOpenOption.CREATE,StandardOpenOption.APPEND);}catch(IOException ignored){}
            child.descendants().forEach(ProcessHandle::destroyForcibly);child.destroyForcibly();
        }
    }
    private void finishAtJvmExit(){
        // Daemon timers disappear when a JVM exits. Keep the parent alive long
        // enough for restoration/exit, then bound the lifetime of our own helper.
        close();long until=System.nanoTime()+TimeUnit.MILLISECONDS.toNanos(policy.exitGraceMs());
        while(System.nanoTime()<until){Process child=process;if(io.isTerminated()&&(child==null||!child.isAlive()))return;try{Thread.sleep(20);}catch(InterruptedException ignored){/* Preserve the restoration grace even during JVM termination. */}}
        terminateOwned();io.shutdownNow();
    }
    void duck(java.util.List<String> ids,double ratio,boolean armed){if(armed&&!ids.isEmpty())request(Map.of("cmd","duck","ids",ids,"ratio",ratio,"armed",true));}
    void restore(double seconds){request(Map.of("cmd","restore","seconds",seconds));}
    String status(){return status;}
    @Override public synchronized void close(){
        if(closed)return;closed=true;for(var request:pending)request.completeExceptionally(new IOException("Session controller closed"));
        try{io.submit(()->{try{if(output!=null){output.write(Json.stringify(Map.of("cmd","shutdown","seq",++sequence)));output.newLine();output.flush();output.close();}}catch(Exception ignored){}});}catch(RejectedExecutionException ignored){}
        io.shutdown();scheduleCleanup();
    }
}
