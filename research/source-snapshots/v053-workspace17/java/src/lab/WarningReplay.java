package lab;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.security.*;

/** Offline parameter replay of measured score CSVs. No inference, labels or audio devices. */
final class WarningReplay {
    record Row(long frame,double siren,double horn,double modelMs,double softwareMs,double cpu,double rss){}
    record Input(List<Row> rows,String csvSha256){}
    record Event(long frame,double inputSeconds,boolean active,boolean cue,double configuredEnvelope){}
    record Result(int windows,int gaps,int activations,int cues,int releases,List<Event> events,WarningState.Config config,String csvSha256){}
    static Input read(Path file)throws Exception{
        if(Files.size(file)>32_000_000)throw new IOException("Score CSV exceeds 32MB review limit");
        byte[] bytes=Files.readAllBytes(file);String text=new String(bytes,StandardCharsets.UTF_8);if(text.startsWith("\ufeff"))text=text.substring(1);
        List<Row> rows=new ArrayList<>();String[] lines=text.split("\\R");if(lines.length<2)throw new IOException("No measured rows");
        List<String> header=Arrays.asList(lines[0].split(",",-1));if(new HashSet<>(header).size()!=header.size())throw new IOException("Duplicate score CSV columns");int frame=index(header,"input_end_frame"),siren=index(header,"siren_score"),horn=index(header,"horn_score");
        long previous=-1;
        for(int i=1;i<lines.length;i++){
            if(lines[i].isBlank())continue;String[] cells=lines[i].split(",",-1);if(cells.length!=header.size())throw new IOException("Malformed numeric score CSV row "+(i+1));
            long end=Long.parseLong(cells[frame]);double s=Double.parseDouble(cells[siren]),h=Double.parseDouble(cells[horn]);
            if(end<WarningBackend.WINDOW||end<=previous||(end-WarningBackend.WINDOW)%WarningBackend.HOP!=0||!Double.isFinite(s)||!Double.isFinite(h)||s<0||s>1||h<0||h>1)throw new IOException("Invalid score/grid at row "+(i+1));
            rows.add(new Row(end,s,h,optional(header,cells,"model_ms"),optional(header,cells,"software_window_ms"),optional(header,cells,"cpu_one_core_pct"),optional(header,cells,"rss_bytes")));previous=end;
            if(rows.size()>200000)throw new IOException("Too many score rows");
        }
        if(rows.isEmpty())throw new IOException("No measured rows");
        return new Input(List.copyOf(rows),HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(bytes)));
    }
    private static int index(List<String> names,String key)throws IOException{int i=names.indexOf(key);if(i<0)throw new IOException("Not a detector score CSV; missing "+key);return i;}
    private static double optional(List<String> names,String[] cells,String key)throws IOException{int i=names.indexOf(key);if(i<0||cells[i].isBlank())return Double.NaN;double v=Double.parseDouble(cells[i]);if(!Double.isFinite(v)||v<0)throw new IOException("Invalid numeric measurement: "+key);return v;}
    static Result replay(Input input,WarningState.Config config){
        WarningState state=new WarningState(config);List<Event> events=new ArrayList<>();long last=-1;int gaps=0,activations=0,cues=0,releases=0;
        for(Row row:input.rows()){
            if(last>=0&&row.frame()-last!=WarningBackend.HOP){gaps++;state.discontinuity();}last=row.frame();
            long ms=Math.round(row.frame()*1000./44100);WarningState.Decision d=state.observe(row.siren(),row.horn(),ms);
            if(d.changed()){if(d.active())activations++;else releases++;}if(d.cue())cues++;
            events.add(new Event(row.frame(),row.frame()/44100.,d.active(),d.cue(),d.musicFactor()));
        }
        return new Result(input.rows().size(),gaps,activations,cues,releases,List.copyOf(events),config,input.csvSha256());
    }
    static String csv(Result result){StringBuilder out=new StringBuilder("input_end_frame,input_seconds,replayed_warning_active,replayed_cue,configured_envelope_not_measured_pcm\n");for(Event e:result.events())out.append(String.format(Locale.ROOT,"%d,%.6f,%b,%b,%.6f%n",e.frame(),e.inputSeconds(),e.active(),e.cue(),e.configuredEnvelope()));return out.toString();}
    static Map<String,Object> metadata(Result result){var c=result.config();Map<String,Object> out=new LinkedHashMap<>();out.put("scope","Offline deterministic replay of actual scores on input context time; no new model inference, measured music PCM, event labels, acoustic response or accuracy");out.put("source_csv_sha256",result.csvSha256());out.put("windows",result.windows());out.put("context_gaps",result.gaps());out.put("replayed_activations",result.activations());out.put("replayed_cues",result.cues());out.put("replayed_releases",result.releases());out.put("settings",Map.of("siren_threshold",c.sirenThreshold(),"horn_threshold",c.hornThreshold(),"confirm_windows",c.confirmWindows(),"hold_seconds",c.holdSeconds(),"cooldown_seconds",c.cooldownSeconds(),"duck_ratio",c.duckRatio(),"restore_seconds",c.restoreSeconds()));out.put("physical_audio_opened",false);return out;}
    static double[] statistics(Input input,java.util.function.ToDoubleFunction<Row> getter){double[] values=input.rows().stream().mapToDouble(getter).filter(Double::isFinite).sorted().toArray();if(values.length==0)return new double[]{Double.NaN,Double.NaN,Double.NaN};double pos=(values.length-1)*.99;int lo=(int)pos;return new double[]{Arrays.stream(values).average().orElse(Double.NaN),values[lo]+(values[Math.min(lo+1,values.length-1)]-values[lo])*(pos-lo),values[values.length-1]};}
}
