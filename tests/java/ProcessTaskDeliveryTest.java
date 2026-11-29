package lab;

import javax.swing.*;
import java.lang.reflect.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;

/** Real, silent auxiliary child processes and a deliberately backlogged EDT; no models/audio. */
public final class ProcessTaskDeliveryTest {
    static void require(boolean ok,String message){if(!ok)throw new AssertionError(message);}
    static ExecutorService executor(ProcessTask task)throws Exception{Field field=ProcessTask.class.getDeclaredField("executor");field.setAccessible(true);return(ExecutorService)field.get(task);}
    static List<String> command(Path root,String code){return List.of(root.resolve(".venv-yamnet/Scripts/python.exe").toString(),"-X","utf8","-c",code);}
    static void completedWorker(ProcessTask task)throws Exception{executor(task).submit(()->{}).get(8,TimeUnit.SECONDS);}
    public static void main(String[] args)throws Exception{
        System.setProperty("lab.testMode","true");Path root=Path.of(args[0]);List<String> checks=new ArrayList<>();AtomicInteger firstCode=new AtomicInteger(999),progress=new AtomicInteger();CountDownLatch blocked=new CountDownLatch(1),release=new CountDownLatch(1),finished=new CountDownLatch(1);
        try(ProcessTask task=new ProcessTask()){
            SwingUtilities.invokeLater(()->{blocked.countDown();try{release.await(15,TimeUnit.SECONDS);}catch(InterruptedException e){Thread.currentThread().interrupt();}});require(blocked.await(3,TimeUnit.SECONDS),"EDT did not block");
            try{
                task.run(command(root,"print('first child completed')"),root,s->progress.incrementAndGet(),(code,text)->{firstCode.set(code);finished.countDown();});completedWorker(task);
                require(task.busy(),"ProcessTask released busy before queued EDT completion; a new import can race with the old callback");checks.add("busy remains true while completed child awaits EDT delivery");
                try{task.run(command(root,"print('must not start')"),root,s->{},(c,t)->{});throw new AssertionError("New task accepted before old completion delivery");}catch(IllegalStateException expected){checks.add("new task rejected until prior UI completion is delivered");}
                task.cancel();
            }finally{release.countDown();}
            require(finished.await(3,TimeUnit.SECONDS),"Completion not delivered");SwingUtilities.invokeAndWait(()->{});require(firstCode.get()==-2&&progress.get()==0&&!task.busy(),"Queued cancellation delivered success or stale progress");checks.add("cancel after child exit suppresses queued progress and delivers cancelled code");
            CountDownLatch next=new CountDownLatch(1);AtomicInteger nextCode=new AtomicInteger(999);
            SwingUtilities.invokeAndWait(()->task.run(command(root,"print('new successful task')"),root,s->{},(code,text)->{nextCode.set(code);next.countDown();}));require(next.await(8,TimeUnit.SECONDS)&&nextCode.get()==0,"Task could not restart after cancellation");checks.add("same task restarts successfully after cancellation delivery");
        }finally{release.countDown();}
        try(ProcessTask task=new ProcessTask()){
            CountDownLatch chain=new CountDownLatch(1);AtomicInteger count=new AtomicInteger();AtomicReference<Throwable> error=new AtomicReference<>();
            SwingUtilities.invokeAndWait(()->task.run(command(root,"print('chain one')"),root,s->{},(code,text)->{try{require(code==0,"First chain failed");count.incrementAndGet();task.run(command(root,"print('chain two')"),root,s->{},(c,t)->{if(c==0)count.incrementAndGet();chain.countDown();});}catch(Throwable e){error.set(e);chain.countDown();}}));
            require(chain.await(10,TimeUnit.SECONDS)&&count.get()==2&&error.get()==null,"Completion callback chaining failed: "+error.get());checks.add("completion callback can reentrantly start the next task");
        }
        try(ProcessTask task=new ProcessTask()){
            CountDownLatch timeout=new CountDownLatch(1);AtomicInteger code=new AtomicInteger(999);
            task.run(command(root,"import time;time.sleep(5)"),root,s->{},(c,t)->{code.set(c);timeout.countDown();},200);
            require(timeout.await(4,TimeUnit.SECONDS)&&code.get()==-3&&!task.busy(),"Watchdog timeout did not finish as timeout");checks.add("bounded auxiliary timeout retains code -3 and releases task after delivery");
        }
        ProcessTask closing=new ProcessTask();CountDownLatch closedBlocked=new CountDownLatch(1),closedRelease=new CountDownLatch(1),closedDone=new CountDownLatch(1);AtomicInteger closedCode=new AtomicInteger(999),closedProgress=new AtomicInteger();
        try{
            SwingUtilities.invokeLater(()->{closedBlocked.countDown();try{closedRelease.await(12,TimeUnit.SECONDS);}catch(InterruptedException e){Thread.currentThread().interrupt();}});require(closedBlocked.await(3,TimeUnit.SECONDS),"Close backlog not established");
            closing.run(command(root,"print('queued before close')"),root,s->closedProgress.incrementAndGet(),(c,t)->{closedCode.set(c);closedDone.countDown();});completedWorker(closing);closing.close();require(executor(closing).isTerminated(),"Close left worker executor alive");closedRelease.countDown();
            require(closedDone.await(3,TimeUnit.SECONDS)&&closedCode.get()==-2&&closedProgress.get()==0,"Close delivered queued success/progress");
            try{closing.run(command(root,"print('must not restart closed task')"),root,s->{},(c,t)->{});throw new AssertionError("Closed task restarted");}catch(IllegalStateException expected){checks.add("close while completion queued suppresses stale progress, cancels result, terminates executor and rejects restart");}
        }finally{closedRelease.countDown();closing.close();}
        Path output=Path.of(args[1]);Files.createDirectories(output.getParent());Files.writeString(output,Json.pretty(Map.of("passed",true,"checks",checks,"java_runtime",System.getProperty("java.runtime.version"),"model_loaded",false,"physical_audio_opened",false,"scope","Actual auxiliary Python children and blocked Swing queue; not model inference or hardware")));System.out.println("PASS "+checks.size()+" auxiliary completion/cancel/restart checks");
    }
}
