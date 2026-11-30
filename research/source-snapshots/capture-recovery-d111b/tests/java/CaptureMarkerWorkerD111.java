package lab;
import java.io.*;
import java.nio.*;
import java.nio.file.*;
import java.util.*;

/** YD01 instrument, NOT YAMNet. Its 'siren' field is a known marker fraction. */
public final class CaptureMarkerWorkerD111 {
    public static void main(String[] args)throws Exception{
        Path trace=Path.of(args[0]);long delay=Long.parseLong(args[1]);
        try(BufferedWriter log=Files.newBufferedWriter(trace);DataInputStream input=new DataInputStream(System.in);DataOutputStream output=new DataOutputStream(System.out)){
            output.writeInt(0x59443031);for(int v:new int[]{42998,44100,390,302})output.writeInt(v);output.flush();
            log.write("sequence,marker_samples,positive_samples,first_value,last_value,minimum,maximum\n");log.flush();
            while(true){int command;try{command=input.readInt();}catch(EOFException done){return;}if(command!=1)throw new IOException("Unknown fixture command");
                long sequence=input.readLong();byte[] bytes=input.readNBytes(42998*4);if(bytes.length!=42998*4)return;
                FloatBuffer pcm=ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN).asFloatBuffer();int markers=0,positive=0;float min=Float.POSITIVE_INFINITY,max=Float.NEGATIVE_INFINITY;
                for(int i=0;i<42998;i++){float x=pcm.get(i);if(!Float.isFinite(x))throw new IOException("Nonfinite virtual PCM");if(x>.25f)markers++;if(x>1e-6f)positive++;min=Math.min(min,x);max=Math.max(max,x);}
                log.write(String.format(Locale.ROOT,"%d,%d,%d,%.9f,%.9f,%.9f,%.9f%n",sequence,markers,positive,pcm.get(0),pcm.get(42997),min,max));log.flush();
                if(sequence>0&&delay>0)Thread.sleep(delay);
                output.writeLong(sequence);for(double d:new double[]{0,0,1,0,1024,markers/42998.,0})output.writeDouble(d);output.flush();
            }
        }
    }
}
