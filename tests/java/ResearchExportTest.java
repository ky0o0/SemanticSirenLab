package lab;
import java.io.*;
import java.nio.file.*;
import java.nio.charset.*;
import java.util.*;
import java.util.concurrent.atomic.*;

/** Actual CSV publication boundaries, including failure and destination races. */
public final class ResearchExportTest {
    interface Action{void run()throws Exception;}
    static void reject(Action action)throws Exception{try{action.run();}catch(IOException expected){return;}throw new AssertionError("Expected protected export rejection");}
    static void retained(Path target,byte[] bytes)throws Exception{if(!Arrays.equals(Files.readAllBytes(target),bytes))throw new AssertionError("Prior destination changed");try(var files=Files.list(target.getParent())){if(files.anyMatch(p->p.getFileName().toString().startsWith(".siren-export-")))throw new AssertionError("Partial file left behind");}}
    public static void main(String[] args)throws Exception{
        Path root=Path.of(args[0]),out=Path.of(args[1]);Files.createDirectories(out);System.setProperty("lab.testMode","true");Ui.initialize(root);var snapshot=ResearchBrowser.load(root,ResearchBrowser.STUDIES.get(0));Path target=out.resolve("published.csv");byte[] csv=snapshot.csv().getBytes(StandardCharsets.UTF_8),old="保留旧CSV,日本語\n1,2\n".getBytes(StandardCharsets.UTF_8);List<String> checks=new ArrayList<>();
        ResearchBrowser.exportSnapshot(root,snapshot,target,false,()->false);retained(target,csv);checks.add("actual published UTF8 CSV exports byte-identically");
        Files.write(target,old);reject(()->ResearchBrowser.exportSnapshot(root,snapshot,target,false,()->false));retained(target,old);checks.add("unapproved existing destination preserved");
        ResearchBrowser.exportSnapshot(root,snapshot,target,true,()->false);retained(target,csv);checks.add("approved replacement publishes complete snapshot");
        Files.write(target,old);reject(()->ResearchBrowser.exportSnapshot(root,snapshot,target,true,()->true));retained(target,old);checks.add("pre-cancelled export preserves destination");
        byte[] large=new byte[200000];AtomicInteger count=new AtomicInteger();reject(()->SafeFileExport.write(large,target,true,()->count.incrementAndGet()>2));retained(target,old);checks.add("mid-write cancellation removes private partial, preserves prior destination");
        Path race=out.resolve("race.csv");AtomicInteger polls=new AtomicInteger();reject(()->SafeFileExport.write(large,race,false,()->{if(polls.incrementAndGet()==3)try{Files.write(race,old);}catch(IOException e){throw new UncheckedIOException(e);}return false;}));retained(race,old);checks.add("late-created destination never overwritten without approval");
        Path original=root.resolve(snapshot.study().csv());byte[] before=Files.readAllBytes(original);reject(()->ResearchBrowser.exportSnapshot(root,snapshot,original,true,()->false));retained(original,before);checks.add("published research source protected even with replacement approval");
        Path directory=out.resolve("not-a-file.csv");Files.createDirectory(directory);Files.write(directory.resolve("keep"),old);reject(()->SafeFileExport.write(csv,directory,true,()->false));retained(directory.resolve("keep"),old);retained(target,old);checks.add("publication failure preserves directory and existing files, removes partial");
        Thread.currentThread().interrupt();try{reject(()->SafeFileExport.write(csv,target,true,()->false));}finally{Thread.interrupted();}retained(target,old);checks.add("shutdown interrupt before publication preserves destination");
        Files.writeString(out.resolve("summary.json"),Json.pretty(Map.of("passed",true,"checks",checks,"java_runtime",System.getProperty("java.runtime.version"),"physical_audio_opened",false,"new_inference_calls",0,"scope","Real local export failures/cancellation; no disk-full, power-loss or multi-file transaction claim")));System.out.println("PASS "+checks.size()+" research export protection groups");
    }
}
