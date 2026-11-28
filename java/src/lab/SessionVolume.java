package lab;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
/** Serialized local Core Audio bridge. Never uses endpoint/system master volume. */
final class SessionVolume implements AutoCloseable {
    private Process process;private BufferedReader input;private BufferedWriter output;private long sequence;
    private final ExecutorService io=new ThreadPoolExecutor(1,1,0,TimeUnit.SECONDS,new ArrayBlockingQueue<>(32),r->{Thread t=new Thread(r,"session-volume-io");t.setDaemon(true);return t;});
    private final java.util.concurrent.atomic.AtomicBoolean heartbeatPending=new java.util.concurrent.atomic.AtomicBoolean();
    private final ScheduledExecutorService pulse=Executors.newSingleThreadScheduledExecutor(r->{Thread t=new Thread(r,"session-volume-heartbeat");t.setDaemon(true);return t;});
    private volatile boolean closed;private volatile String status="Not connected";
    SessionVolume(Path root){
        io.submit(()->{try{
            Files.createDirectories(root.resolve(".runtime"));ProcessBuilder b=new ProcessBuilder("powershell.exe","-NoProfile","-Mta","-ExecutionPolicy","Bypass","-File",root.resolve("scripts/audio_sessions.ps1").toString(),"-ParentId",""+ProcessHandle.current().pid(),"-Journal",root.resolve(".runtime/detection-volume-journal.json").toString());b.directory(root.toFile());b.redirectError(ProcessBuilder.Redirect.appendTo(root.resolve(".runtime/session-volume-errors.log").toFile()));process=b.start();input=new BufferedReader(new InputStreamReader(process.getInputStream(),StandardCharsets.UTF_8));output=new BufferedWriter(new OutputStreamWriter(process.getOutputStream(),StandardCharsets.UTF_8));
            Object hello=Json.parse(input.readLine());if(!(hello instanceof Map<?,?> m)||!Boolean.TRUE.equals(m.get("ready")))throw new IOException("Core Audio handshake failed");status="Core Audio session API ready";
        }catch(Exception e){status="Session API unavailable; use built-in player: "+e.getMessage();}});
        pulse.scheduleAtFixedRate(()->{if(!closed&&heartbeatPending.compareAndSet(false,true))request(Map.of("cmd","heartbeat")).whenComplete((r,e)->heartbeatPending.set(false));},1,1,TimeUnit.SECONDS);
    }
    CompletableFuture<Map<?,?>> request(Map<String,Object> command){
        CompletableFuture<Map<?,?>> result=new CompletableFuture<>();if(closed){result.completeExceptionally(new IOException("Session controller closed"));return result;}
        try{io.submit(()->{try{
            if(process==null||!process.isAlive()||output==null)throw new IOException(status);
            Map<String,Object> c=new LinkedHashMap<>(command);long id=++sequence;c.put("seq",id);output.write(Json.stringify(c));output.newLine();output.flush();String line=input.readLine();if(line==null)throw new EOFException("Session service stopped");
            Object parsed=Json.parse(line);if(!(parsed instanceof Map<?,?> m)||!(m.get("seq")instanceof Number n)||n.longValue()!=id||!Boolean.TRUE.equals(m.get("ok")))throw new IOException("Session command rejected: "+line);
            result.complete((Map<?,?>)m.get("result"));
        }catch(Exception e){status=e.getMessage();result.completeExceptionally(e);}});}catch(RejectedExecutionException e){result.completeExceptionally(new IOException("Session command queue full or closed"));}return result.orTimeout(8,TimeUnit.SECONDS);
    }
    void duck(java.util.List<String> ids,double ratio,boolean armed){if(armed&&!ids.isEmpty())request(Map.of("cmd","duck","ids",ids,"ratio",ratio,"armed",true));}
    void restore(double seconds){request(Map.of("cmd","restore","seconds",seconds));}
    String status(){return status;}
    @Override public synchronized void close(){if(closed)return;closed=true;pulse.shutdownNow();try{io.submit(()->{try{if(output!=null){output.write(Json.stringify(Map.of("cmd","shutdown","seq",++sequence)));output.newLine();output.flush();output.close();}}catch(Exception ignored){}});}catch(RejectedExecutionException ignored){}io.shutdown();}
}
