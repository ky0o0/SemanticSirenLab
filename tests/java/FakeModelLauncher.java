package lab;
import java.nio.file.*;
import java.util.*;
/** Mimics a Windows venv launcher with a persistent interpreter descendant. */
public final class FakeModelLauncher {
 public static void main(String[] args)throws Exception{
  List<String> command=new ArrayList<>(List.of(Path.of(System.getProperty("java.home"),"bin/java.exe").toString(),"-cp",System.getProperty("java.class.path"),"lab.FakeModelWorker"));command.addAll(Arrays.asList(args));Process child=new ProcessBuilder(command).inheritIO().start();child.waitFor();
 }
}
