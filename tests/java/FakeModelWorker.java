package lab;
import java.io.*;
import java.nio.*;
/** Protocol-only child. Not an AI model; never imports audio APIs. */
public final class FakeModelWorker {
 public static void main(String[] args)throws Exception{
  Thread.sleep(Long.parseLong(args[0]));DataInputStream in=new DataInputStream(System.in);DataOutputStream out=new DataOutputStream(System.out);out.writeInt(0x59443031);for(int n:new int[]{42998,44100,390,302})out.writeInt(n);out.flush();
  while(true){int cmd;try{cmd=in.readInt();}catch(EOFException done){return;}if(cmd==3)return;if(cmd!=1)throw new IOException("Unknown command");long id=in.readLong();byte[] pcm=in.readNBytes(42998*4);if(pcm.length!=42998*4)return;Thread.sleep(Long.parseLong(args[1]));double score=Math.abs(ByteBuffer.wrap(pcm).order(ByteOrder.LITTLE_ENDIAN).getFloat());out.writeLong(id+(Boolean.parseBoolean(args[2])?1:0));for(double d:new double[]{1,0,1,0,1024,score,0})out.writeDouble(d);out.flush();}
 }
}
