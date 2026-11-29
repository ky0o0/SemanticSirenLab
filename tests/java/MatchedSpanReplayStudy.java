package lab;
import java.nio.file.*;
import java.util.*;
import java.lang.reflect.*;
import java.io.*;
/** Separately declared post-hoc extension; reuses the frozen initial replay loop. */
public final class MatchedSpanReplayStudy {
    public static void main(String[] args)throws Exception{
        Path input=Path.of(args[0]),output=Path.of(args[1]);Map<String,List<ShortHopReplayStudy.Row>> groups=new LinkedHashMap<>();
        for(String line:Files.readAllLines(input).subList(1,Files.readAllLines(input).size())){
            String[] c=line.split(",",-1);groups.computeIfAbsent(c[0],key->new ArrayList<>()).add(new ShortHopReplayStudy.Row(Integer.parseInt(c[1]),Long.parseLong(c[2]),Double.parseDouble(c[3]),Double.parseDouble(c[4]),Double.parseDouble(c[5]),Double.parseDouble(c[6])));
        }
        if(groups.size()!=183||groups.values().stream().anyMatch(rows->rows.size()!=42))throw new IllegalArgumentException("Incomplete frozen cache");
        Method replay=ShortHopReplayStudy.class.getDeclaredMethod("replay",List.class,int.class,int.class);replay.setAccessible(true);
        try(BufferedWriter writer=Files.newBufferedWriter(output)){
            writer.write("case_id,hop_ms,confirm_windows,minimum_observation_span_ms,cached_windows,activation_count,first_activation_context_end_ms,first_minus_scheduled_insertion_ms\n");
            for(var group:groups.entrySet())for(int[] setting:new int[][]{{1,5},{2,3},{4,2}}){
                var result=(ShortHopReplayStudy.Outcome)replay.invoke(null,group.getValue(),setting[0],setting[1]);String first=result.first()==null?"":result.first().toString(),delay=result.first()==null||group.getKey().startsWith("bg")?"":Long.toString(result.first()-3000);
                writer.write(String.format(Locale.ROOT,"%s,%d,%d,480,%d,%d,%s,%s%n",group.getKey(),120*setting[0],setting[1],result.windows(),result.activations(),first,delay));
            }
        }
        System.out.println("Post-hoc matched480ms observation span replayed on same cache;549 rows, no model/audio");
    }
}
