package lab;
import java.nio.file.Path;
import javax.swing.SwingUtilities;

/** Combined hop + chart: 160 ms scores join as lines and a whole 30 min run at 160 ms keeps its earliest score. */
public final class LiveHopChartTest {
    private static void check(boolean ok,String why){if(!ok)throw new AssertionError(why);System.out.println("ok  "+why);}
    public static void main(String[] a)throws Exception{
        System.setProperty("lab.testMode","true");Ui.initialize(Path.of(a[0]));
        long shortHop=WarningWindowBuffer.SHORT_HOP,longHop=WarningBackend.HOP;
        check(LiveMonitorView.joins(0,shortHop,shortHop)&&!LiveMonitorView.joins(0,longHop,shortHop),"160 ms neighbours join; a 480 ms gap in a 160 ms run is a break");
        check(LiveMonitorView.joins(0,longHop,longHop)&&!LiveMonitorView.joins(0,shortHop,longHop),"480 ms runs keep the original rule");
        check(!LiveMonitorView.joins(-1,shortHop,shortHop),"first point never joins");
        long minutes=30,count=minutes*60*44100/shortHop;
        check(LiveMonitorView.MAX_SCORES>=count,"capacity holds 30 min of 160 ms scores ("+count+")");
        SwingUtilities.invokeAndWait(()->{
            LiveMonitorView v=new LiveMonitorView();v.begin(1,shortHop);
            check(v.hop()==shortHop,"run hop is recorded");
            long first=WarningBackend.WINDOW;
            for(long i=0;i<count;i++)v.add(i==0?.95:.01,.01,first+i*shortHop,i==0,i==0);
            v.showAll();LiveMonitorView.Snapshot s=v.snapshot();
            check(!s.scores().isEmpty()&&s.scores().get(0).end()==first&&s.scores().get(0).siren()>.9,"earliest high score still shown after Show all");
            check(s.scores().size()>=count-1,"whole run kept ("+s.scores().size()+" scores)");
            v.begin(2);check(v.hop()==longHop,"default begin returns to 480 ms");
        });
        System.out.println("PASS live hop chart");
    }
}
