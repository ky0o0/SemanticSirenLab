package lab;
import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
/** 有界异步CSV，磁盘/格式化离开音频线程；失败或积压不可悄悄丢日志。 */
final class SessionLog implements AutoCloseable {
    private final ArrayBlockingQueue<String[]> queue=new ArrayBlockingQueue<>(4096);
    private final AtomicReference<IOException> failure=new AtomicReference<>();
    private volatile boolean finish;
    private final Thread writer;
    SessionLog(Path file,String header)throws IOException{
        BufferedWriter stream=Files.newBufferedWriter(file);stream.write(header);stream.newLine();
        writer=new Thread(()->{
            try(stream){int count=0;while(!finish||!queue.isEmpty()){
                String[] row=queue.poll(100,TimeUnit.MILLISECONDS);if(row==null)continue;
                stream.write(String.join(",",row));stream.newLine();if(++count%100==0)stream.flush();
            }}catch(Exception e){failure.set(new IOException("CSV log failed",e));}
        },"session-csv");writer.setDaemon(true);writer.start();
    }
    void append(Object... values)throws IOException{
        if(failure.get()!=null)throw failure.get();String[] text=new String[values.length];
        for(int i=0;i<values.length;i++)text[i]=values[i]==null?"":values[i].toString();
        if(!queue.offer(text))throw new IOException("CSV queue full; experiment stopped instead of dropping data");
    }
    @Override public void close()throws IOException{
        finish=true;
        try{writer.join(3000);}catch(InterruptedException e){Thread.currentThread().interrupt();throw new IOException("CSV close interrupted",e);}
        if(writer.isAlive())throw new IOException("CSV writer did not close");if(failure.get()!=null)throw failure.get();
    }
}
