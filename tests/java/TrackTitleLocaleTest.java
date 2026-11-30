package lab;

import javax.swing.*;
import javax.swing.border.TitledBorder;
import java.nio.file.*;
import java.util.*;

/** Verify repaint invalidation after a localized border changes, not audio/model behavior. */
public final class TrackTitleLocaleTest {
    private static final class DirtyTracker extends RepaintManager {
        JComponent watched;int dirty;
        @Override public void addDirtyRegion(JComponent c,int x,int y,int w,int h){if(c==watched)dirty++;super.addDirtyRegion(c,x,y,w,h);}
    }
    public static void main(String[] args)throws Exception{
        System.setProperty("lab.testMode","true");Ui.initialize(Path.of(args[0]));List<String> checks=new ArrayList<>();String[] failure={null};
        SwingUtilities.invokeAndWait(()->{
            RepaintManager old=RepaintManager.currentManager(null);DirtyTracker tracker=new DirtyTracker();RepaintManager.setCurrentManager(tracker);
            try{
                for(String key:List.of("sim.result","sim.music","sim.environment")){
                    Ui.language="en";Ui.applyDefaults();PcmTransport transport=new PcmTransport(()->false,()->null,()->.1,()->1,text->{});
                    AudioTrackPanel panel=new AudioTrackPanel(Ui.t(key),transport,()->{},path->{});panel.setSize(480,120);tracker.watched=panel;
                    try{
                        for(String language:List.of("zh","ja","en")){
                            Ui.language=language;Ui.applyDefaults();tracker.dirty=0;panel.refresh();
                            if(!((TitledBorder)panel.getBorder()).getTitle().equals(Ui.t(key)))throw new AssertionError("Localized border text wrong");
                            if(tracker.dirty==0)throw new AssertionError("Border text changed without repaint invalidation: "+key+" "+language);
                            checks.add(key+" "+language+": localized title requests repaint");
                            tracker.dirty=0;panel.refresh();if(tracker.dirty!=0)throw new AssertionError("Unchanged border triggers needless panel repaint");
                            checks.add(key+" "+language+": unchanged title avoids extra repaint");
                        }
                        if(transport.playing()||transport.processedFrames()!=0)throw new AssertionError("Locale check started audio");
                        checks.add(key+": no transport playback or PCM");
                    }finally{panel.close();tracker.watched=null;}
                }
            }catch(Throwable e){failure[0]=e.toString();}finally{RepaintManager.setCurrentManager(old);}
        });
        Map<String,Object> result=new LinkedHashMap<>();result.put("passed",failure[0]==null);result.put("checks",checks);result.put("failure",failure[0]);result.put("java_runtime",System.getProperty("java.runtime.version"));result.put("physical_audio_opened",false);result.put("new_AI_calls",0);
        Path output=Path.of(args[1]);Files.createDirectories(output.getParent());if(Files.exists(output))throw new IllegalArgumentException("Keep prior evidence");Files.writeString(output,Json.pretty(result));
        if(failure[0]!=null)throw new AssertionError(failure[0]);System.out.println("PASS "+checks.size()+" localized border invalidation checks; no AI/audio");
    }
}
