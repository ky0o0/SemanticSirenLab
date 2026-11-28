package lab;
import java.io.*;
import java.nio.*;
import java.nio.file.*;
import java.util.*;
import javax.sound.sampled.*;
/** Dumps the real Java PCM -> IPC -> model path without opening any sound line. */
final class FileParity {
    static void run(Path root,Path input,Path out,int frames,String targets)throws Exception{
        if(Files.exists(out))throw new IOException("Parity output already exists; preserve it");
        if(!Set.of(416,832,1664).contains(frames))throw new IllegalArgumentException("Unsupported block");
        Backend.mask(targets);byte[] pcm;
        try(AudioInputStream original=AudioSystem.getAudioInputStream(input.toFile());AudioInputStream converted=AudioSystem.getAudioInputStream(AudioEngine.STEREO,original)){
            pcm=converted.readNBytes(44100*4*10+1);if(pcm.length>44100*4*10||pcm.length%4!=0||pcm.length==0)throw new IOException("Parity probe accepts at most 10 seconds stereo PCM");
        }
        float[] samples=AudioEngine.decode(pcm,2),output=new float[samples.length],window=new float[(frames+64)*2];
        Files.createDirectories(out);
        try(AudioInputStream decoded=new AudioInputStream(new ByteArrayInputStream(pcm),AudioEngine.STEREO,pcm.length/4)){AudioSystem.write(decoded,AudioFileFormat.Type.WAVE,out.resolve("java-decoded.wav").toFile());}
        try(Backend backend=new Backend(root,1,frames,()->false,targets,false)){
            for(int start=0;start<samples.length/2;start+=frames){
                Arrays.fill(window,0);for(int i=0;i<frames+64;i++){int at=start+i-32;if(at>=0&&at<samples.length/2){window[i*2]=samples[at*2];window[i*2+1]=samples[at*2+1];}}
                float[] y=backend.process(window).audio();int valid=Math.min(frames,samples.length/2-start);System.arraycopy(y,0,output,start*2,valid*2);
            }
        }
        // IEEE float WAV, no gain compensation, clipping, limiter, output line or playback.
        ByteBuffer b=ByteBuffer.allocate(44+output.length*4).order(ByteOrder.LITTLE_ENDIAN);
        b.put(new byte[]{'R','I','F','F'}).putInt(36+output.length*4).put(new byte[]{'W','A','V','E','f','m','t',' '}).putInt(16).putShort((short)3).putShort((short)2).putInt(44100).putInt(44100*8).putShort((short)8).putShort((short)32).put(new byte[]{'d','a','t','a'}).putInt(output.length*4);
        for(float value:output){if(!Float.isFinite(value))throw new IOException("Nonfinite output");b.putFloat(value);}
        Files.write(out.resolve("java-output.wav"),b.array());
        Files.writeString(out.resolve("summary.json"),Json.pretty(Map.of("kind","Java PCM/IPC official model parity probe","frames",samples.length/2,"block_frames",frames,"targets",targets,"physical_audio_opened",false,"playback_postprocessing_applied",false)));
    }
}
