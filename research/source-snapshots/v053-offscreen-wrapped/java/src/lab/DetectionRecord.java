package lab;
import java.nio.file.*;
import java.util.*;

/** Bounded local detector record index. Never scans extraction history or outside the project. */
record DetectionRecord(String id,Path folder,Path scores,Map<String,Object> summary){
    @SuppressWarnings("unchecked") static List<DetectionRecord> scan(Path root)throws Exception{
        Map<String,Path> folders=new TreeMap<>();
        Path publicData=root.resolve("research/data"),experiments=root.resolve("experiments"),files=experiments.resolve("detection");
        for(Path base:List.of(publicData,experiments,files)){
            if(!Files.isDirectory(base)||Files.isSymbolicLink(base))continue;
            try(var children=Files.list(base)){
                for(Path child:children.filter(p->Files.isDirectory(p)&&!Files.isSymbolicLink(p)).toList()){
                    String name=child.getFileName().toString();boolean direct=base.equals(files);
                    if(!direct&&!name.startsWith("detection-pipeline-v05"))continue;
                    if(direct&&!name.matches("\\d{4}-\\d{2}-\\d{2}T[0-9.Z-]+"))continue;
                    if(Files.isRegularFile(child.resolve("summary.json"))||direct&&Files.isRegularFile(child.resolve("failure.json")))folders.put((direct?"file/":"pipeline/")+name,child);
                }
            }
        }
        List<DetectionRecord> result=new ArrayList<>();List<String> ids=new ArrayList<>(folders.keySet());ids.sort(Comparator.<String>comparingLong(id->{try{return Files.getLastModifiedTime(folders.get(id)).toMillis();}catch(Exception unavailable){return 0;}}).reversed().thenComparing(Comparator.naturalOrder()));
        for(String id:ids){
            if(result.size()>=200)break;Path folder=folders.get(id),summary=folder.resolve(Files.isRegularFile(folder.resolve("summary.json"))?"summary.json":"failure.json");
            if(Files.size(summary)>256000||Files.isSymbolicLink(summary))continue;
            Path scores=folder.resolve(Files.isRegularFile(folder.resolve("scores.csv"))?"scores.csv":"windows.csv");
            if(!Files.isRegularFile(scores)||Files.isSymbolicLink(scores))continue;
            try{Object parsed=Json.parse(Files.readString(summary));if(parsed instanceof Map<?,?> value)result.add(new DetectionRecord(id,folder,scores,Collections.unmodifiableMap((Map<String,Object>)value)));}catch(Exception malformed){/* A malformed record cannot prevent opening valid records. */}
        }
        return List.copyOf(result);
    }
    @Override public String toString(){return id;}
}
