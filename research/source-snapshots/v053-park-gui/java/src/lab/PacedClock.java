package lab;
import java.util.concurrent.locks.LockSupport;
import java.util.function.BooleanSupplier;
/** Monotonic, interruptible and cancellable waiting. No spinning or global timer changes. */
final class PacedClock {
    private static final BooleanSupplier ALWAYS=()->true;
    static void await(long deadline)throws InterruptedException{await(deadline,ALWAYS);}
    static void await(long deadline,BooleanSupplier active)throws InterruptedException{
        long left;while(active.getAsBoolean()&&(left=deadline-System.nanoTime())>0){LockSupport.parkNanos(Math.min(left,20_000_000L));if(Thread.interrupted())throw new InterruptedException("Paced clock interrupted");}
    }
}
