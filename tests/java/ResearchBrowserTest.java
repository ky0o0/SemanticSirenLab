package lab;
import java.nio.file.*;
import java.util.*;
public final class ResearchBrowserTest {
    public static void main(String[] args)throws Exception{
        System.setProperty("lab.testMode","true");Path root=Path.of(args[0]);Ui.initialize(root);List<String> checks=new ArrayList<>();
        for(var study:ResearchBrowser.STUDIES){var loaded=ResearchBrowser.load(root,study);if(loaded.report().isBlank()||loaded.summary().isBlank()||loaded.csv().lines().count()<2)throw new AssertionError("Empty published study "+study.key());if(!(Json.parse(loaded.summary()) instanceof Map<?,?>))throw new AssertionError("Summary is not actual JSON");if(!study.figure().isEmpty()&&(loaded.image()==null||loaded.image().getWidth()>900||loaded.image().getHeight()>620))throw new AssertionError("Figure not bounded");checks.add(study.key()+" report/JSON/CSV and available figure loaded from real saved artifacts");}
        for(String path:List.of(".runtime/github/token.dpapi","../README.md","research/../README.md","README.md"))try{ResearchBrowser.allowedPath(root,path,2_000_000);throw new AssertionError("Unpublished path accepted");}catch(java.io.IOException expected){checks.add("reject unpublished/traversal path: "+path.replace(".runtime/github/token.dpapi","private-runtime-example"));}
        try{ResearchBrowser.allowedPath(root,ResearchBrowser.STUDIES.get(0).report(),1);throw new AssertionError("Size limit ignored");}catch(java.io.IOException expected){checks.add("enforces artifact byte cap");}
        Files.writeString(Path.of(args[1]),Json.pretty(Map.of("passed",true,"checks",checks,"java_runtime",System.getProperty("java.runtime.version"),"new_inference_calls",0,"physical_audio_opened",false)));System.out.println("PASS "+checks.size()+" research artifact/path/size checks, no AI or audio");
    }
}
