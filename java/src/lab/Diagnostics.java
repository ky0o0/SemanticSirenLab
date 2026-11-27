package lab;
import java.lang.management.*;
import java.nio.file.*;
import java.util.*;
final class Diagnostics {
    static void run(Path root)throws Exception{
        var os=ManagementFactory.getPlatformMXBean(com.sun.management.OperatingSystemMXBean.class);var rows=new ArrayList<Map<String,Object>>();
        for(int i=0;i<30;i++){
            long t=System.nanoTime();double value=os.getCpuLoad();double ms=(System.nanoTime()-t)/1e6;
            Map<String,Object> row=new LinkedHashMap<>();row.put("call",i);row.put("operation","getCpuLoad");row.put("ms",ms);row.put("value",value);rows.add(row);
        }
        for(int i=0;i<30;i++){
            long t=System.nanoTime();long value=os.getProcessCpuTime();double ms=(System.nanoTime()-t)/1e6;
            Map<String,Object> row=new LinkedHashMap<>();row.put("call",i);row.put("operation","getProcessCpuTime");row.put("ms",ms);row.put("value",value);rows.add(row);
        }
        Path folder=root.resolve("experiments/diagnostics");Files.createDirectories(folder);Files.writeString(folder.resolve("telemetry-cost.json"),Json.stringify(rows));System.out.println(Json.stringify(rows));
    }
}
