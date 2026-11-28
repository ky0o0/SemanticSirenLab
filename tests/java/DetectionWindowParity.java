package lab;
import java.nio.file.*;
import java.util.*;
import java.io.*;
/** Same harness can load the preserved stage1 JAR or the current JAR. Never opens audio. */
public final class DetectionWindowParity {
    public static void main(String[] args)throws Exception{
        System.setProperty("lab.testMode","true");Path root=Path.of(args[0]),source=Path.of(args[1]),out=Path.of(args[2]);
        if(Files.exists(out))throw new IOException("Earlier parity CSV preserved");Files.createDirectories(out.getParent());byte[] pcm=WarningAudio.readPcm(source,600);float[] samples=new float[pcm.length/2];AudioEngine.decodeInto(pcm,2,pcm.length/4,samples,0);long last=-1;
        try(WarningBackend b=new WarningBackend(root,()->false);BufferedWriter csv=Files.newBufferedWriter(out)){
            csv.write("input_end_frame,siren_score,horn_score,model_ms,software_window_ms\n");
            for(int at=0;at<pcm.length/4;){int n=Math.min(882,pcm.length/4-at);long previous=b.offered();b.offer(samples,at*2,n,at);at+=n;
                if(b.offered()!=previous){long until=System.nanoTime()+5_000_000_000L;while(b.completed()+b.skipped()<b.offered()&&b.error()==null&&System.nanoTime()<until)Thread.sleep(1);if(b.error()!=null)throw new IOException(b.error());var s=b.latest();if(s==null||s.inputEndFrame()==last)throw new AssertionError("No fresh measured score");last=s.inputEndFrame();csv.write(String.format(Locale.ROOT,"%d,%.12f,%.12f,%.6f,%.6f%n",s.inputEndFrame(),s.siren(),s.horn(),s.modelMs(),s.softwareWindowMs()));csv.flush();}
            }
            if(b.skipped()!=0||b.completed()!=b.offered())throw new AssertionError("Unexpected skipped/incomplete parity windows");System.out.println("Actual model parity CSV: "+b.completed()+" windows, first normative endpoint "+WarningBackend.WINDOW);
        }
    }
}
