package lab;
import java.nio.file.*;
import java.security.*;
import java.util.*;

/** Synthetic controller interventions + idealized read-block echo-boundary analysis only. */
public final class CooldownStudyD109 {
    static String sha(Path p)throws Exception{return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(p)));}
    static String lfSha(Path p)throws Exception{return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(Files.readString(p).replace("\r\n","\n").getBytes(java.nio.charset.StandardCharsets.UTF_8)));}
    static void require(boolean b,String why){if(!b)throw new IllegalStateException(why);}
    static WarningState.Config config(){return new WarningState.Config(.2,.2,1,1.5,8,.5,2);}
    static final class PerClass {
        final boolean[] active=new boolean[2],pending=new boolean[2];final long[] quiet={-1,-1},last={-1,-1};long lastAny=-1;final int spacing;
        PerClass(int spacing){this.spacing=spacing;}
        void gap(){Arrays.fill(quiet,-1);}
        int observe(double[] score,long ms){int eligible=0;for(int c=0;c<2;c++){
            boolean high=score[c]>=.2,low=score[c]<.13;
            if(active[c]){if(!low)quiet[c]=-1;else if(quiet[c]<0)quiet[c]=ms;if(quiet[c]>=0&&ms-quiet[c]>=1500){active[c]=false;pending[c]=false;}}
            else if(high){active[c]=true;quiet[c]=-1;pending[c]=last[c]<0||ms-last[c]>=8000;}
            if(!high)pending[c]=false; // Do not issue a delayed notification on now-quiet evidence.
            if(pending[c]&&high)eligible|=1<<c;
        }
        if(eligible!=0&&(lastAny<0||ms-lastAny>=spacing)){lastAny=ms;for(int c=0;c<2;c++)if((eligible&(1<<c))!=0){last[c]=ms;pending[c]=false;}return eligible;}
        return 0;}
    }
    public static void main(String[] args)throws Exception{
        Path root=Path.of(args[0]),out=Path.of(args[1]);require(!Files.exists(out),"Choose new result directory");Map<?,?> protocol=(Map<?,?>)Json.parse(Files.readString(root.resolve("research/protocols/cooldown-d109.json")));
        Map<?,?> hashes=(Map<?,?>)protocol.get("frozen_source_sha256"),lf=(Map<?,?>)protocol.get("frozen_source_lf_sha256");for(var e:hashes.entrySet())require(sha(root.resolve(e.getKey().toString())).equals(e.getValue())||lfSha(root.resolve(e.getKey().toString())).equals(lf.get(e.getKey())),"Frozen source changed: "+e.getKey());
        Map<?,?> loaded=(Map<?,?>)protocol.get("loaded_production_class_sha256");for(Class<?> type:List.of(WarningState.class,WarningWindowBuffer.class)){try(var in=type.getResourceAsStream(type.getSimpleName()+".class")){require(HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(in.readAllBytes())).equals(loaded.get(type.getSimpleName())),"Loaded class differs from frozen production: "+type);}}
        List<?> scenarios=(List<?>)protocol.get("scenarios");StringBuilder summary=new StringBuilder("scenario,policy,observations,notification_commands,scripted_target_rises,target_rises_without_same_or_later_command,maximum_command_delay_from_scripted_rise_ms\n");StringBuilder trace=new StringBuilder("scenario,policy,grid_index,input_frame,scripted_siren_score,scripted_horn_score,active,music_factor,notification_class_mask\n");
        int gateChecks=0;for(Object item:scenarios){Map<?,?> sc=(Map<?,?>)item;String name=sc.get("id").toString();Set<Integer> siren=ints(sc.get("siren_high_indices")),horn=ints(sc.get("horn_high_indices")),missing=ints(sc.get("missing_indices"));int length=((Number)sc.get("grid_length")).intValue();
            List<double[]> baseline=new ArrayList<>();for(String policy:List.of("production_shared8s","research_class8s_spacing0","research_class8s_spacing1500")){
                WarningState duck=new WarningState(config());PerClass variant=policy.equals("production_shared8s")?null:new PerClass(policy.endsWith("1500")?1500:0);int cues=0,observations=0;boolean gap=false;List<long[]> commands=new ArrayList<>();List<long[]> rises=new ArrayList<>();boolean[] previousHigh=new boolean[2];
                for(int i=0;i<length;i++){
                    long frame=WarningBackend.WINDOW+(long)i*WarningBackend.HOP,ms=Math.round(frame*1000./44100);boolean[] high={siren.contains(i),horn.contains(i)};
                    for(int c=0;c<2;c++){if(high[c]&&!previousHigh[c])rises.add(new long[]{ms,1<<c});previousHigh[c]=high[c];}
                    if(missing.contains(i)){gap=true;continue;}if(gap){duck.discontinuity();if(variant!=null)variant.gap();gap=false;}
                    double[] value={high[0]?.8:0,high[1]?.8:0};WarningState.Decision d=duck.observe(value[0],value[1],ms);int mask=variant==null?(d.cue()?(high[0]?1:0)|(high[1]?2:0):0):variant.observe(value,ms);
                    if(mask!=0){cues++;commands.add(new long[]{ms,mask});}if(variant==null)baseline.add(new double[]{d.active()?1:0,d.musicFactor()});else{double[] expected=baseline.get(observations);require(expected[0]==(d.active()?1:0)&&Double.doubleToLongBits(expected[1])==Double.doubleToLongBits(d.musicFactor()),"Ducking changed in notification-only intervention");gateChecks++;}observations++;
                    trace.append(String.format(Locale.ROOT,"%s,%s,%d,%d,%.1f,%.1f,%s,%.12g,%d\n",name,policy,i,frame,value[0],value[1],d.active(),d.musicFactor(),mask));
                }
                int unmatched=0;long maximumDelay=0;for(int k=0;k<rises.size();k++){long[] rise=rises.get(k);long nextSame=rises.stream().filter(x->x[1]==rise[1]&&x[0]>rise[0]).mapToLong(x->x[0]).min().orElse(Long.MAX_VALUE);long command=commands.stream().filter(x->(x[1]&rise[1])!=0&&x[0]>=rise[0]&&x[0]<nextSame).mapToLong(x->x[0]).min().orElse(-1);if(command<0)unmatched++;else maximumDelay=Math.max(maximumDelay,command-rise[0]);}
                summary.append(name+","+policy+","+observations+","+cues+","+rises.size()+","+unmatched+","+maximumDelay+"\n");
            }
        }
        StringBuilder echo=new StringBuilder("cue_frames,cue_start_phase_frames,ideal_gate_end_frame,resume_read_end_frame,policy,retained_tail_frames,first_fresh_window_end_frame,ideal_context_unavailable_ms,first_offer_read_end_frame,ideal_read_offer_unavailable_ms\n");
        for(int cue:new int[]{10584,44100,88200})for(int phase:new int[]{0,220,837})for(boolean discardFirst:new boolean[]{false,true}){
            long start=44100+phase,end=start+cue+15435,resume=((end+881)/882)*882;WarningWindowBuffer b=new WarningWindowBuffer();List<WarningWindowBuffer.Window> windows=new ArrayList<>();long retained=0,offer=0;
            for(long blockEnd=resume;windows.isEmpty();blockEnd+=882){if(discardFirst&&blockEnd==resume)continue;float[] stereo=new float[1764];for(int f=0;f<882;f++)if(blockEnd-882+f<end){stereo[f*2]=stereo[f*2+1]=1;retained++;}b.offer(stereo,0,882,blockEnd-882,windows::add);offer=blockEnd;}
            long marked=0;for(float x:windows.get(0).mono())if(x==1)marked++;require(marked==retained,"Sentinel tail retention accounting mismatch");if(discardFirst)require(marked==0,"Conservative isolated variant retained tail sentinel");
            long first=windows.get(0).endFrame();echo.append(cue+","+phase+","+end+","+resume+","+(discardFirst?"research_discard_first_read":"current_read_end_predicate")+","+marked+","+first+","+((first-start)*1000./44100)+","+offer+","+((offer-start)*1000./44100)+"\n");
        }
        Files.createDirectories(out);Files.writeString(out.resolve("policies.csv"),summary);Files.writeString(out.resolve("traces.csv"),trace);Files.writeString(out.resolve("ideal-echo-boundaries.csv"),echo);Files.writeString(out.resolve("summary.json"),Json.pretty(Map.of("scope","Synthetic classifier-score controller study and ideal read-clock/frame sentinel model; no AI, audio, device timestamps or event labels","scenarios",scenarios.size(),"notification_policies",3,"unchanged_music_active_envelope_checks",gateChecks,"ideal_echo_conditions",18,"new_AI_calls",0,"physical_microphone_opened",false,"physical_audio_opened",false,"production_unchanged",true,"protocol_sha256",sha(root.resolve("research/protocols/cooldown-d109.json")))));System.out.println("Saved synthetic notification and ideal echo-boundary research; production unchanged");
    }
    static Set<Integer> ints(Object a){Set<Integer> s=new HashSet<>();for(Object n:(List<?>)a)s.add(((Number)n).intValue());return s;}
}
