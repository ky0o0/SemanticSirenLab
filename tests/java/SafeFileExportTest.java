package lab;
import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.atomic.*;

/** Real local file operations, interruption and destination races. No AI/audio. */
public final class SafeFileExportTest {
    interface Operation{void run()throws Exception;}
    static void require(boolean ok,String message){if(!ok)throw new AssertionError(message);}
    static void rejected(Operation op)throws Exception{try{op.run();throw new AssertionError("Expected export rejection");}catch(IOException expected){}}
    static void retained(Path target,byte[] expected)throws Exception{require(Arrays.equals(Files.readAllBytes(target),expected),"Existing destination corrupted");try(var paths=Files.list(target.getParent())){require(paths.noneMatch(p->p.getFileName().toString().startsWith(".siren-export-")),"Partial export left behind");}}
    public static void main(String[] args)throws Exception{
        Path output=Path.of(args[0]);Files.createDirectories(output);Path source=output.resolve("source.bin"),target=output.resolve("export.bin");byte[] bytes=new byte[3*1024*1024],old="original destination".getBytes(java.nio.charset.StandardCharsets.UTF_8);new Random(492).nextBytes(bytes);Files.write(source,bytes);List<String> checks=new ArrayList<>();
        SafeFileExport.copy(source,target,false,()->false);require(Arrays.equals(Files.readAllBytes(target),bytes),"New export differs");checks.add("new export byte-identical");
        Files.write(target,old);SafeFileExport.copy(source,target,true,()->false);require(Arrays.equals(Files.readAllBytes(target),bytes),"Approved replacement differs");checks.add("approved replacement byte-identical");
        Files.write(target,old);rejected(()->SafeFileExport.copy(source,target,false,()->false));retained(target,old);checks.add("existing unapproved destination preserved");
        rejected(()->SafeFileExport.copy(source,target,true,()->true));retained(target,old);checks.add("pre-cancellation preserves destination");
        AtomicInteger polls=new AtomicInteger();rejected(()->SafeFileExport.copy(source,target,true,()->polls.incrementAndGet()>4));retained(target,old);checks.add("mid-copy cancellation preserves destination and removes partial");
        rejected(()->SafeFileExport.copy(source,source,true,()->false));require(Arrays.equals(Files.readAllBytes(source),bytes),"Source overwritten");checks.add("source self-export protected");
        rejected(()->SafeFileExport.copy(output.resolve("absent.bin"),target,true,()->false));retained(target,old);checks.add("missing source preserves destination");
        Thread.currentThread().interrupt();try{rejected(()->SafeFileExport.copy(source,target,true,()->false));}finally{Thread.interrupted();}retained(target,old);checks.add("shutdown interruption preserves destination");
        Path race=output.resolve("concurrent.bin");AtomicInteger racePolls=new AtomicInteger();rejected(()->SafeFileExport.copy(source,race,false,()->{if(racePolls.incrementAndGet()==4)try{Files.write(race,old);}catch(IOException e){throw new UncheckedIOException(e);}return false;}));retained(race,old);checks.add("destination created during copy is not overwritten");
        Path nonexistent=output.resolve("absent-dir/result.bin");rejected(()->SafeFileExport.copy(source,nonexistent,false,()->false));require(!Files.exists(nonexistent.getParent()),"Unexpected parent created");checks.add("missing destination directory rejected");
        Files.writeString(output.resolve("summary.json"),Json.pretty(Map.of("passed",true,"checks",checks,"java_runtime",System.getProperty("java.runtime.version"),"physical_audio_opened",false,"new_inference_calls",0,"scope","Actual local export data integrity; not disk-full or power-loss emulation")));System.out.println("PASS "+checks.size()+" real file export integrity checks");
    }
}
