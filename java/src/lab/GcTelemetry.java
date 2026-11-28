package lab;
import java.lang.management.*;
import java.util.*;
import javax.management.*;
import javax.management.openmbean.CompositeData;
import com.sun.management.GarbageCollectionNotificationInfo;
/** Bounded, asynchronous JMX GC observations. Does not force GC or run on the input clock. */
final class GcTelemetry implements AutoCloseable {
    record Event(long startUptimeMs,long endUptimeMs,long durationMs,long receivedNanos,String collector,String action,String cause){}
    private final List<Event> events=new ArrayList<>();private final List<NotificationEmitter> emitters=new ArrayList<>();private int dropped,malformed;
    private final NotificationListener listener=(notification,handback)->{
        if(!notification.getType().equals(GarbageCollectionNotificationInfo.GARBAGE_COLLECTION_NOTIFICATION))return;
        try{var info=GarbageCollectionNotificationInfo.from((CompositeData)notification.getUserData());var gc=info.getGcInfo();synchronized(events){if(events.size()<512)events.add(new Event(gc.getStartTime(),gc.getEndTime(),gc.getDuration(),System.nanoTime(),info.getGcName(),info.getGcAction(),info.getGcCause()));else dropped++;}}
        catch(RuntimeException invalid){synchronized(events){malformed++;}}
    };
    GcTelemetry(){for(var bean:ManagementFactory.getGarbageCollectorMXBeans())if(bean instanceof NotificationEmitter emitter){emitter.addNotificationListener(listener,null,null);emitters.add(emitter);}}
    List<Event> snapshot(){synchronized(events){return List.copyOf(events);}}
    int dropped(){synchronized(events){return dropped;}}int malformed(){synchronized(events){return malformed;}}
    public void close(){for(var emitter:emitters)try{emitter.removeNotificationListener(listener);}catch(ListenerNotFoundException ignored){}emitters.clear();}
}
