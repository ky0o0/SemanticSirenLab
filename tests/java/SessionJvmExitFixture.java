package lab;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;

/** Exits only this dedicated child JVM with a virtual helper; never the computer. */
public final class SessionJvmExitFixture {
    public static void main(String[] args)throws Exception{
        Path root=Path.of(args[0]);String mode=args[1];SessionVolume bridge=SessionVolumeFaultTest.start(root,mode);
        long until=System.nanoTime()+TimeUnit.SECONDS.toNanos(4);
        while(SessionVolumeFaultTest.process(bridge)==null&&System.nanoTime()<until)Thread.sleep(10);
        Process child=SessionVolumeFaultTest.process(bridge);if(child==null)throw new AssertionError("No virtual helper started");
        if(mode.equals("stall")){SessionVolumeFaultTest.waitReady(bridge);bridge.request(Map.of("cmd","list"));Thread.sleep(50);}
        System.out.println(child.pid());System.out.flush();System.exit(0);
    }
}
