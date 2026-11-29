package lab;
import java.io.*;
import java.lang.reflect.*;
import java.nio.file.*;
import java.util.*;
/** Cached taxonomy candidate only; not a production model or warning-class change. */
public final class CandidateHornReplayStudy {
    record Component(int index,long frame,double siren,double parent,double child){}
    public static void main(String[] args)throws Exception{
        Map<String,List<Component>> cases=new LinkedHashMap<>();List<String> lines=Files.readAllLines(Path.of(args[0]));
        if(!lines.get(0).equals("case_id,window_index,input_end_frame,siren390,horn302,toot303,candidate_max302303"))throw new IllegalArgumentException("Unexpected explicit candidate components");
        for(String line:lines.subList(1,lines.size())){String[] c=line.split(",",-1);int index=Integer.parseInt(c[1]);long frame=Long.parseLong(c[2]);double parent=Double.parseDouble(c[4]),child=Double.parseDouble(c[5]);if(Double.parseDouble(c[6])!=Math.max(parent,child))throw new IllegalArgumentException("Candidate aggregation changed");cases.computeIfAbsent(c[0],key->new ArrayList<>()).add(new Component(index,frame,Double.parseDouble(c[3]),parent,child));}
        if(cases.size()!=183||cases.values().stream().anyMatch(rows->rows.size()!=42))throw new IllegalArgumentException("Incomplete cache");
        Method replay=ShortHopReplayStudy.class.getDeclaredMethod("replay",List.class,int.class,int.class);replay.setAccessible(true);
        try(BufferedWriter writer=Files.newBufferedWriter(Path.of(args[1]))){
            writer.write("case_id,hop_ms,confirm_windows,minimum_first_last_span_ms,horn_definition,activation_count,cue_count,first_activation_context_end_ms,first_minus_scheduled_insertion_ms\n");
            for(var entry:cases.entrySet())for(int[] setting:new int[][]{{1,1},{1,2},{1,5},{2,1},{2,2},{2,3},{4,1},{4,2}})for(boolean candidate:new boolean[]{false,true}){
                List<ShortHopReplayStudy.Row> rows=new ArrayList<>();for(Component c:entry.getValue())rows.add(new ShortHopReplayStudy.Row(c.index(),c.frame(),c.siren(),candidate?Math.max(c.parent(),c.child()):c.parent(),Double.NaN,Double.NaN));
                // Timing is deliberately absent: same cached scores, no new timed calls.
                var result=(ShortHopReplayStudy.Outcome)replay.invoke(null,rows,setting[0],setting[1]);String first=result.first()==null?"":result.first().toString(),delay=result.first()==null||entry.getKey().startsWith("bg")?"":Long.toString(result.first()-3000);
                writer.write(String.format(Locale.ROOT,"%s,%d,%d,%d,%s,%d,%d,%s,%s%n",entry.getKey(),120*setting[0],setting[1],120*setting[0]*(setting[1]-1),candidate?"research_max302303":"baseline302",result.activations(),result.cues(),first,delay));
            }
        }
        System.out.println("Taxonomy candidate and baseline replayed2928 rows; same actual state, no AI/audio/default changes");
    }
}
