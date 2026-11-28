package lab;
import java.nio.file.*;
import java.nio.channels.*;
import java.lang.reflect.*;
import java.util.*;
import javax.sound.sampled.*;
import java.io.*;
/** No model or physical audio: cache ownership, actual-score replay and file FFT mathematics. */
public final class DetectionWorkspaceTest {
    private static final List<String> passed=new ArrayList<>();
    private static void check(String label,boolean condition){if(!condition)throw new AssertionError(label);passed.add(label);}
    public static void main(String[] args)throws Exception{
        Path root=Path.of(args[0]).toAbsolutePath().normalize(),test=Files.createTempDirectory(root.resolve(".runtime"),"workspace-unit-");List<DetectionCache> caches=new ArrayList<>();Path original=test.resolve("original.wav"),bad=test.resolve("bad.csv");Path unknown=null;
        try{
            Files.write(original,new byte[]{1,3,5,7});DetectionCache first=new DetectionCache(test);caches.add(first);Path imported=first.allocate();Files.copy(original,imported);
            DetectionCache second=new DetectionCache(test);caches.add(second);check("other live cache is protected by file lock",Files.exists(imported));check("original source is outside ownership",!first.discard(original)&&Arrays.equals(Files.readAllBytes(original),new byte[]{1,3,5,7}));
            first.close();check("own import removed on close",!Files.exists(imported));check("original source preserved after close",Files.exists(original));
            Path orphan=second.allocate();Files.write(orphan,new byte[]{2,4,6});Field channel=DetectionCache.class.getDeclaredField("channel");channel.setAccessible(true);((FileChannel)channel.get(second)).close();
            DetectionCache third=new DetectionCache(test);caches.add(third);check("marked unlocked crash cache reclaimed",!Files.exists(orphan));
            Path own=third.allocate();Files.write(own,new byte[]{9});unknown=own.getParent().resolve("unknown-do-not-remove.txt");Files.writeString(unknown,"test-only unknown file");third.close();
            DetectionCache fourth=new DetectionCache(test);caches.add(fourth);check("unknown contents preserved",Files.exists(unknown));Files.delete(unknown);unknown=null;
            DetectionCache fifth=new DetectionCache(test);caches.add(fifth);check("closed cache rejects new imports",rejectsAllocation(first));
            WarningReplay.Input measured=WarningReplay.read(root.resolve("research/data/file-clock-v053/park_gui/scores.csv"));var config=new WarningState.Config(.35,.35,2,1.5,8,.5,2);var result=WarningReplay.replay(measured,config);
            check("actual GUI CSV contains49 measured windows",measured.rows().size()==49);check("default actual-score replay preserves one cue and no gap",result.cues()==1&&result.gaps()==0);check("replay leaves source unchanged",WarningReplay.read(root.resolve("research/data/file-clock-v053/park_gui/scores.csv")).csvSha256().equals(measured.csvSha256()));
            var gapInput=new WarningReplay.Input(List.of(new WarningReplay.Row(42998,.9,0,1,2,3,4),new WarningReplay.Row(42998+2*21168,.9,0,1,2,3,4)),"synthetic-unit-data");check("missing context cannot confirm a warning",WarningReplay.replay(gapInput,config).cues()==0&&WarningReplay.replay(gapInput,config).gaps()==1);
            Files.writeString(bad,"input_end_frame,siren_score,horn_score\n42998,NaN,0\n");check("nonfinite score rejected",rejectsCsv(bad));Files.writeString(bad,"input_end_frame,siren_score,horn_score\n42998,.9,0\n42998,.9,0\n");check("duplicate context rejected",rejectsCsv(bad));
            float[] dc=new float[4096];Arrays.fill(dc,.25f);double area=Arrays.stream(SpectralPanel.periodogram(dc)).map(db->Math.pow(10,db/10)*44100/2048.).sum();check("one-sided PSD conserves DC window energy",Math.abs(area-.0625)<1e-8);
            int frames=44100*2;byte[] pcm=new byte[frames*4];for(int i=0;i<frames;i++){short value=(short)Math.round(Math.sin(2*Math.PI*440*i/44100.)*.25*32767);for(int c=0;c<2;c++){pcm[i*4+c*2]=(byte)value;pcm[i*4+c*2+1]=(byte)(value>>8);}}Files.delete(original);try(AudioInputStream in=new AudioInputStream(new ByteArrayInputStream(pcm),AudioEngine.STEREO,frames)){AudioSystem.write(in,AudioFileFormat.Type.WAVE,original.toFile());}
            var audio=RecordedAudioView.analyze(original);check("streaming envelope covers exact generated file",audio.frames()==frames&&audio.envelope().size()==1600);double[] spectrum=audio.spectra()[0];int peak=0;for(int i=1;i<spectrum.length;i++)if(spectrum[i]>spectrum[peak])peak=i;check("actual FFT peak matches known440Hz",Math.abs(peak*44100./2048-440)<44100./2048);check("snapshot final frame is actual EOF",Math.abs(audio.snapshotEnds()[audio.snapshotEnds().length-1]-2)<1e-12);
            Files.writeString(Path.of(args[1]),Json.pretty(Map.of("passed",true,"java_runtime",System.getProperty("java.runtime.version"),"checks",passed,"count",passed.size(),"physical_audio_opened",false,"ai_model_loaded",false,"scope","Actual saved score replay plus synthetic mathematical/ownership regressions; not detection accuracy or listening")));System.out.println("PASS "+passed.size()+" workspace checks; no model/devices");
        }finally{
            for(var cache:caches)cache.close();if(unknown!=null)Files.deleteIfExists(unknown);Files.deleteIfExists(original);Files.deleteIfExists(bad);
            // Only named test directories; no recursive delete, originals or other sessions.
            Path base=test.resolve(".runtime/detection-cache");if(Files.isDirectory(base))try(var children=Files.list(base)){for(Path child:children.toList()){Files.deleteIfExists(child.resolve("owner.lock"));Files.deleteIfExists(child.resolve("cache-policy.txt"));Files.deleteIfExists(child);}}
            Files.deleteIfExists(base);Files.deleteIfExists(test.resolve(".runtime"));Files.deleteIfExists(test);
        }
    }
    private static boolean rejectsAllocation(DetectionCache cache){try{cache.allocate();return false;}catch(IllegalStateException expected){return true;}}
    private static boolean rejectsCsv(Path file){try{WarningReplay.read(file);return false;}catch(Exception expected){return true;}}
}
