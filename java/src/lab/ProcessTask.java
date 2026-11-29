package lab;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.function.*;
import javax.swing.*;
/** UI后台任务：等待退出、检查退出码；取消/关闭时清理整个自有子进程树。 */
final class ProcessTask implements AutoCloseable {
    private final ExecutorService executor=Executors.newSingleThreadExecutor(r->{Thread t=new Thread(r,"app-task");t.setDaemon(true);return t;});
    private final ScheduledExecutorService watchdog=Executors.newSingleThreadScheduledExecutor(r->{Thread t=new Thread(r,"file-task-watchdog");t.setDaemon(true);return t;});
    private volatile Process process;private volatile boolean cancelled,closed,timedOut;private boolean busy;private long generation;
    synchronized boolean busy(){return busy;}
    synchronized void run(List<String> command,Path root,Consumer<String> progress,BiConsumer<Integer,String> finished){
        run(command,root,progress,finished,20*60*1000L);
    }
    synchronized void run(List<String> command,Path root,Consumer<String> progress,BiConsumer<Integer,String> finished,long timeoutMillis){
        if(timeoutMillis<100||timeoutMillis>60*60*1000L)throw new IllegalArgumentException("Bounded task timeout required");
        if(busy||closed)throw new IllegalStateException("Another task is running");busy=true;cancelled=false;timedOut=false;
        long taskId=++generation;
        ScheduledFuture<?> timeout=watchdog.schedule(()->{synchronized(this){if(!busy||generation!=taskId)return;timedOut=true;Process child=process;if(child!=null)kill(child);}},timeoutMillis,TimeUnit.MILLISECONDS);
        executor.submit(()->{int exit=-1;StringBuilder text=new StringBuilder();
            try{
                Process child=new ProcessBuilder(command).directory(root.toFile()).redirectErrorStream(true).start();process=child;
                if(cancelled||closed||timedOut)kill(child);
                try(BufferedReader reader=child.inputReader(StandardCharsets.UTF_8)){
                    String line;while((line=reader.readLine())!=null){if(text.length()<100000)text.append(line).append('\n');String value=line;SwingUtilities.invokeLater(()->{synchronized(this){if(!closed&&!cancelled&&generation==taskId)progress.accept(value);}});}
                }
                exit=child.waitFor();if(cancelled)exit=-2;else if(timedOut){exit=-3;text.append("Bounded task timeout after ").append(timeoutMillis).append(" ms");}
            }catch(Exception e){if(cancelled)exit=-2;else if(timedOut){exit=-3;text.append("Bounded task timeout: ");}text.append(e);}
            finally{timeout.cancel(false);Process child=process;if(child!=null&&child.isAlive())kill(child);process=null;}
            int result=exit;String log=text.toString();SwingUtilities.invokeLater(()->{
                synchronized(this){
                    if(generation!=taskId)return;
                    // The transaction includes its UI delivery, not merely child exit.
                    // Release on EDT immediately before the callback: user events cannot
                    // start another import before old state is applied, and the callback
                    // itself may reentrantly start the next task under this same lock.
                    busy=false;finished.accept(cancelled?-2:result,log);
                }
            });
        });
    }
    private static void kill(Process child){child.descendants().forEach(p->p.destroyForcibly());child.destroyForcibly();}
    void cancel(){cancelled=true;Process child=process;if(child!=null)kill(child);}
    @Override public void close(){closed=true;cancel();executor.shutdownNow();watchdog.shutdownNow();if(!Thread.currentThread().getName().equals("app-task"))try{executor.awaitTermination(2,TimeUnit.SECONDS);}catch(InterruptedException e){Thread.currentThread().interrupt();}}
}
