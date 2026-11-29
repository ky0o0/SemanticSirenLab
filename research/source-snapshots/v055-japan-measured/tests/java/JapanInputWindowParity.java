package lab;
import javax.sound.sampled.*;
import java.io.*;
import java.nio.*;
import java.nio.file.*;
import java.security.*;
import java.util.*;
/** Actual production Java decode/window buffer on prepared file PCM, no devices/models. */
public final class JapanInputWindowParity {
    public static void main(String[] args)throws Exception{
        System.setProperty("lab.testMode","true");WarningWindowBuffer buffer=new WarningWindowBuffer();List<String> rows=new ArrayList<>(List.of("input_end_frame,mono44100_sha256"));
        java.util.function.Consumer<WarningWindowBuffer.Window> sink=window->{try{ByteBuffer bytes=ByteBuffer.allocate(window.mono().length*4).order(ByteOrder.LITTLE_ENDIAN);for(float sample:window.mono())bytes.putFloat(sample);rows.add(window.endFrame()+","+HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(bytes.array())));}catch(Exception e){throw new RuntimeException(e);}};
        long total=0;try(AudioInputStream raw=AudioSystem.getAudioInputStream(Path.of(args[0]).toFile());AudioInputStream input=AudioSystem.getAudioInputStream(AudioEngine.STEREO,raw)){
            byte[] block=new byte[882*4];float[] stereo=new float[882*2];
            while(true){int used=0;while(used<block.length){int n=input.read(block,used,block.length-used);if(n<0)break;if(n==0)throw new IOException("No PCM progress");used+=n;}if(used==0)break;if(used%4!=0)throw new IOException("Partial PCM frame");int count=used/4;AudioEngine.decodeInto(block,2,count,stereo,0);buffer.offer(stereo,0,count,total,sink);total+=count;if(used<block.length)break;}
        }
        long finalEnd=total<=42998?42998:42998+((total-42998+21167)/21168)*21168;int padding=(int)(finalEnd-total);if(padding>0)buffer.offer(new float[padding*2],0,padding,total,sink);
        Files.write(Path.of(args[1]),rows);System.out.println("Produced "+(rows.size()-1)+" actual Java file context hashes; no audio/model");
    }
}
