package lab;
import java.nio.file.*;
import java.util.*;
import java.io.*;

/** Offline replay of cached experimental grids using the production WarningState. */
public final class ShortHopReplayStudy {
    record Row(int index,long frame,double siren,double horn,double model,double resample){}
    record Outcome(int windows,int activations,int cues,int high,Long first,double model,double resample,double maxHorn,double maxSiren,long lastFrame){}
    private static Outcome replay(List<Row> rows,int divisor,int confirm){
        WarningState state=new WarningState(new WarningState.Config(.35,.35,confirm,1.5,8,.5,2));int count=0,activations=0,cues=0,high=0;Long first=null;double model=0,pre=0,horn=0,siren=0;long last=0;
        for(Row row:rows)if(row.index()%divisor==0){
            long now=row.frame()*1000/44100;WarningState.Decision decision=state.observe(row.siren(),row.horn(),now);count++;model+=row.model();pre+=row.resample();horn=Math.max(horn,row.horn());siren=Math.max(siren,row.siren());last=row.frame();
            if(row.horn()>=.35||row.siren()>=.35)high++;
            if(decision.changed()&&decision.active()){activations++;if(first==null)first=now;}if(decision.cue())cues++;
        }
        return new Outcome(count,activations,cues,high,first,model,pre,horn,siren,last);
    }
    private static void selfTest(){
        List<Row> rows=List.of(new Row(0,42998,.9,0,1,1),new Row(1,48290,.9,0,1,1));
        if(replay(rows,1,2).first()!=1095L||replay(rows,2,2).first()!=null||replay(rows,4,2).first()!=null||replay(rows,4,1).first()!=975L)throw new AssertionError("Grid subset/replay mismatch");
        System.out.println("PASS synthetic cache decimation and actual WarningState confirmation; no model/audio");
    }
    public static void main(String[] args)throws Exception{
        if(args.length==1&&args[0].equals("--self-test")){selfTest();return;}
        Path input=Path.of(args[0]),output=Path.of(args[1]);Map<String,List<Row>> groups=new LinkedHashMap<>();
        try(BufferedReader reader=Files.newBufferedReader(input)){
            if(!Objects.equals(reader.readLine(),"case_id,window_index,input_end_frame,siren_score,horn_score,model_ms,resample_ms,input_vector_sha256"))throw new IllegalArgumentException("Unexpected score columns");
            String line;while((line=reader.readLine())!=null){String[] c=line.split(",",-1);if(c.length!=8||!c[0].matches("bg[0-2]|h[0-4]-b[0-2]-d(120|240|480|960)-s(-5|5|15)"))throw new IllegalArgumentException("Unexpected case row");
                Row row=new Row(Integer.parseInt(c[1]),Long.parseLong(c[2]),Double.parseDouble(c[3]),Double.parseDouble(c[4]),Double.parseDouble(c[5]),Double.parseDouble(c[6]));
                if(!Double.isFinite(row.model())||!Double.isFinite(row.resample())||row.model()<0||row.resample()<0||!c[7].matches("[a-f0-9]{64}"))throw new IllegalArgumentException("Invalid measured timing/hash");
                List<Row> rows=groups.computeIfAbsent(c[0],key->new ArrayList<>());if(row.index()!=rows.size()||row.frame()!=42998+5292L*row.index())throw new IllegalArgumentException("Grid gap");rows.add(row);
            }
        }
        if(groups.size()!=183||groups.values().stream().anyMatch(rows->rows.size()!=42))throw new IllegalArgumentException("Incomplete frozen cases");
        try(BufferedWriter writer=Files.newBufferedWriter(output)){
            writer.write("case_id,hop_ms,confirm_windows,cached_windows,positive_score_windows,activation_count,cue_count,first_activation_context_end_ms,first_minus_scheduled_insertion_ms,before_scheduled_insertion,model_sum_ms,resample_sum_ms,nominal_model_budget_fraction_6s,max_horn_score,max_siren_score,last_observed_context_frame\n");
            for(var group:groups.entrySet())for(int divisor:new int[]{1,2,4})for(int confirm:new int[]{1,2}){
                Outcome result=replay(group.getValue(),divisor,confirm);boolean background=group.getKey().startsWith("bg");String first=result.first()==null?"":result.first().toString(),delay=background||result.first()==null?"":Long.toString(result.first()-3000),before=background||result.first()==null?"":Boolean.toString(result.first()<3000);
                writer.write(String.format(Locale.ROOT,"%s,%d,%d,%d,%d,%d,%d,%s,%s,%s,%.9f,%.9f,%.12f,%.9f,%.9f,%d%n",group.getKey(),120*divisor,confirm,result.windows(),result.high(),result.activations(),result.cues(),first,delay,before,result.model(),result.resample(),result.model()/6000,result.maxHorn(),result.maxSiren(),result.lastFrame()));
            }
        }
        Files.writeString(output.resolveSibling(output.getFileName()+".json"),Json.pretty(Map.of("actual_production_state","lab.WarningState","cases",183,"source_groups",8,"configurations_per_case",6,"rows",1098,"java_runtime",System.getProperty("java.runtime.version"),"physical_audio_opened",false,"default_app_configuration_changed",false,"accuracy_measured",false,"scope","Offline cached-score replay on context-end milliseconds; delays relative to scheduled recording insertion, not reviewed semantic events or acoustic output; nominal model budget excludes IO and all App overhead")));
        System.out.println("Replayed183 artificial cases x6 hop/confirmation settings using actual App WarningState; no accuracy labels");
    }
}
