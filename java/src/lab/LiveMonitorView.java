package lab;

import javax.swing.*;
import java.awt.*;
import java.awt.event.*;
import java.awt.geom.Path2D;
import java.util.*;
import java.util.List;

/** Shared input-frame timeline; scalar levels only in a bounded in-memory history. No recording. */
final class LiveMonitorView extends JPanel {
    static final long RATE=44100,HISTORY=RATE*60*30,SPAN=RATE*30;static final int MAX_LEVELS=95_000,MAX_SCORES=12_000,WHOLE_BUCKETS=1_500;static final long MIN_SPAN=RATE*2;
    record Score(long end,double siren,double horn,boolean active,boolean cue){}
    record Snapshot(List<InputLevel.Sample> levels,List<Score> scores,long left,long right,long cursor,double sirenThreshold,double hornThreshold){}
    private final ArrayDeque<InputLevel.Sample> levels=new ArrayDeque<>();private final ArrayDeque<Score> scores=new ArrayDeque<>();
    private long cursor=-1,generation=-1;private boolean whole,live=true;private long viewSpan=SPAN,viewRight;private double sirenThreshold=.2,hornThreshold=.2;
    private volatile Snapshot display=new Snapshot(List.of(),List.of(),0,RATE*5,-1,.2,.2);
    private final JCheckBox rms=new JCheckBox(Ui.t("live.level.rms"),true),peak=new JCheckBox(Ui.t("live.level.peak"),true),markers=new JCheckBox(Ui.t("live.level.markers"),true),shading=new JCheckBox(Ui.t("live.level.shading"),true);
    private final Plot levelPlot=new Plot(false),scorePlot=new Plot(true);
    private final JSplitPane split=new JSplitPane(JSplitPane.VERTICAL_SPLIT,levelPlot,scorePlot);
    LiveMonitorView(){
        super(new BorderLayout(4,4));JButton follow=new JButton(Ui.t("live.level.follow"));follow.addActionListener(e->{synchronized(this){cursor=-1;live=true;whole=false;viewSpan=SPAN;}refresh();});
        JButton all=new JButton(Ui.t("live.level.all"));all.addActionListener(e->showAll());
        JPanel options=Main.row(rms,peak,markers,shading,follow,all);add(options,BorderLayout.NORTH);add(split,BorderLayout.CENTER);
        split.setResizeWeight(.65);split.setContinuousLayout(true);split.setOneTouchExpandable(true);
        split.addComponentListener(new ComponentAdapter(){private boolean initialized;public void componentResized(ComponentEvent e){if(!initialized&&split.getHeight()>300){initialized=true;split.setDividerLocation(.65);}}});
        for(JCheckBox option:new JCheckBox[]{rms,peak,markers,shading})option.addActionListener(e->refresh());setPreferredSize(new Dimension(650,560));
    }
    synchronized void level(InputLevel.Sample sample){
        if(!levels.isEmpty()&&sample.endFrame()<=levels.getLast().endFrame())return;
        levels.addLast(sample);long cutoff=sample.endFrame()-HISTORY;
        while(!levels.isEmpty()&&(levels.getFirst().endFrame()<cutoff||levels.size()>MAX_LEVELS))levels.removeFirst();
        trimScores(cutoff);
    }
    synchronized void level(InputLevel.Sample sample,long run){if(run==generation)level(sample);}
    /** Score spacing of the current run: 480 ms default, 160 ms when Live uses the short hop. */
    private volatile long hop=WarningBackend.HOP;
    long hop(){return hop;}
    /** Two scores are drawn as one line only when they are adjacent windows of the run's own hop. */
    static boolean joins(long previous,long end,long hop){return previous>=0&&end-previous==hop;}
    void showAll(){synchronized(this){whole=true;live=false;cursor=-1;}refresh();}
    void begin(long run){begin(run,WarningBackend.HOP);}
    void begin(long run,long runHop){if(runHop<1)throw new IllegalArgumentException("hop");hop=runHop;synchronized(this){generation=run;levels.clear();scores.clear();cursor=-1;resetView();}refresh();}
    private void resetView(){live=true;whole=false;viewSpan=SPAN;viewRight=0;}
    synchronized void add(double siren,double horn,long end,boolean active,boolean cue){
        if(!scores.isEmpty()&&end<=scores.getLast().end())return;
        scores.addLast(new Score(end,siren,horn,active,cue));trimScores(end-HISTORY);
    }
    private void trimScores(long cutoff){while(!scores.isEmpty()&&(scores.getFirst().end()<cutoff||scores.size()>MAX_SCORES))scores.removeFirst();}
    void thresholds(double siren,double horn){synchronized(this){sirenThreshold=siren;hornThreshold=horn;}refresh();}
    void clear(){synchronized(this){levels.clear();scores.clear();cursor=-1;resetView();}refresh();}
    private long first(){return !levels.isEmpty()?levels.getFirst().startFrame():!scores.isEmpty()?scores.getFirst().end():0;}
    private long last(){return !levels.isEmpty()?levels.getLast().endFrame():!scores.isEmpty()?scores.getLast().end():0;}
    /** Pan or zoom: a window that reaches the newest input follows live input again. */
    void setView(long left,long right){
        synchronized(this){
            long end=last(),first=first(),total=Math.max(RATE*5,end-first),span=Math.min(Math.max(MIN_SPAN,right-left),total);
            right=left+span;if(right>=end){right=end;live=true;}else live=false;
            if(right-span<first)right=first+span;
            whole=false;viewSpan=span;viewRight=right;
        }
        refresh();
    }
    private void refresh(){
        synchronized(this){
            // Captured frames, not artificially padded file contexts, define the visible end.
            long end=last(),first=first(),left,right;
            if(whole){left=first;right=Math.max(first+RATE*5,end);}
            else if(live){left=Math.max(0,end-viewSpan);right=Math.max(left+Math.min(viewSpan,RATE*5),end);}
            else{left=Math.max(first,Math.min(viewRight,end)-viewSpan);right=left+viewSpan;}
            if(cursor>=0)cursor=Math.max(left,Math.min(Math.min(end,right),cursor));
            List<InputLevel.Sample> shownLevels=levelsIn(left,right);if(shownLevels.size()>WHOLE_BUCKETS)shownLevels=decimate(shownLevels,left,right);
            List<Score> naturalScores=visibleScores(left,Math.min(right,levels.isEmpty()?Long.MAX_VALUE:end));
            display=new Snapshot(List.copyOf(shownLevels),naturalScores,left,right,cursor,sirenThreshold,hornThreshold);
        }
        repaint();
    }
    /** Scores in view, plus the one just before it so an alert already active at the left edge is not drawn as a new onset. */
    private List<Score> visibleScores(long left,long end){
        ArrayList<Score> out=new ArrayList<>();Iterator<Score> it=scores.descendingIterator();
        while(it.hasNext()){Score row=it.next();if(row.end()>end)continue;out.add(row);if(row.end()<left)break;}
        Collections.reverse(out);return out;
    }
    /** Levels overlapping [left,right]; scans from the newest end, so the live view stays cheap while 30 min are kept. */
    private List<InputLevel.Sample> levelsIn(long left,long right){
        ArrayList<InputLevel.Sample> out=new ArrayList<>();Iterator<InputLevel.Sample> it=levels.descendingIterator();
        while(it.hasNext()){InputLevel.Sample row=it.next();if(row.startFrame()>right)continue;if(row.endFrame()<left)break;out.add(row);}
        Collections.reverse(out);return out;
    }
    /** Only when points would crowd the plot: at most WHOLE_BUCKETS points, keeping each bucket's maximum RMS and peak. */
    private static List<InputLevel.Sample> decimate(List<InputLevel.Sample> rows,long left,long right){
        long bucket=Math.max(1,(right-left+WHOLE_BUCKETS-1)/WHOLE_BUCKETS);ArrayList<InputLevel.Sample> out=new ArrayList<>();
        long index=-1,start=0,stop=0;double rms=Double.NEGATIVE_INFINITY,peak=Double.NEGATIVE_INFINITY;boolean gated=false;
        for(InputLevel.Sample row:rows){
            long b=(row.endFrame()-left)/bucket;
            if(b!=index||row.startFrame()!=stop){if(index>=0)out.add(new InputLevel.Sample(start,stop,rms,peak,gated));index=b;start=row.startFrame();rms=Double.NEGATIVE_INFINITY;peak=Double.NEGATIVE_INFINITY;gated=false;}
            stop=row.endFrame();rms=Math.max(rms,row.rmsDbfs());peak=Math.max(peak,row.peakDbfs());gated|=row.echoSuppressed();
        }
        if(index>=0)out.add(new InputLevel.Sample(start,stop,rms,peak,gated));return out;
    }
    Snapshot snapshot(){return display;}
    static String db(double value){return Double.isInfinite(value)&&value<0?"−∞":String.format(Locale.ROOT,"%.1f",value);}
    private final class Plot extends JPanel {
        private final boolean scoresOnly;private static final int LEFT=58,RIGHT=18,TOP=65,BOTTOM=36;
        Plot(boolean score){scoresOnly=score;setMinimumSize(new Dimension(220,150));MouseAdapter pointer=new MouseAdapter(){
            private int pressX;private long pressLeft,pressRight;private boolean panning;
            private double t(MouseEvent e){return Math.max(0,Math.min(1,(e.getX()-LEFT)/(double)Math.max(1,getWidth()-LEFT-RIGHT)));}
            public void mousePressed(MouseEvent e){Snapshot s=display;pressX=e.getX();pressLeft=s.left();pressRight=s.right();panning=false;synchronized(LiveMonitorView.this){cursor=Math.round(s.left()+t(e)*(s.right()-s.left()));}refresh();}
            public void mouseDragged(MouseEvent e){int dx=e.getX()-pressX;if(!panning&&Math.abs(dx)<4)return;panning=true;double perPixel=(pressRight-pressLeft)/(double)Math.max(1,getWidth()-LEFT-RIGHT);long shift=Math.round(-dx*perPixel);setView(pressLeft+shift,pressRight+shift);}
            public void mouseWheelMoved(MouseWheelEvent e){Snapshot s=display;double t=t(e);long anchor=Math.round(s.left()+t*(s.right()-s.left()));long span=Math.round((s.right()-s.left())*Math.pow(1.25,e.getPreciseWheelRotation()));long left=anchor-Math.round(t*span);setView(left,left+span);}
        };addMouseListener(pointer);addMouseMotionListener(pointer);addMouseWheelListener(pointer);}
        private int x(long frame,Snapshot s){return LEFT+(int)Math.round((frame-s.left())*(getWidth()-LEFT-RIGHT)/(double)Math.max(1,s.right()-s.left()));}
        private int y(double value){double normalized=scoresOnly?Math.max(0,Math.min(1,value)):(Math.max(-96,Math.min(0,value))+96)/96.;return TOP+(int)Math.round((1-normalized)*Math.max(1,getHeight()-TOP-BOTTOM));}
        protected void paintComponent(Graphics raw){
            super.paintComponent(raw);Snapshot s=display;Graphics2D g=(Graphics2D)raw.create();g.setRenderingHint(RenderingHints.KEY_ANTIALIASING,RenderingHints.VALUE_ANTIALIAS_ON);g.setColor(Ui.chartBackground());g.fillRect(0,0,getWidth(),getHeight());
            int width=Math.max(1,getWidth()-LEFT-RIGHT),height=Math.max(1,getHeight()-TOP-BOTTOM);long selected=s.cursor()<0?(s.levels().isEmpty()?s.right():s.levels().get(s.levels().size()-1).endFrame()):s.cursor();
            g.setColor(Ui.foreground());g.drawString(Ui.t(scoresOnly?"live.level.scores":"live.level.title"),10,19);
            if(scoresOnly){Score selectedScore=null;for(Score row:s.scores())if(row.end()<=selected&&selected-row.end()<hop)selectedScore=row;
                g.drawString(selectedScore==null?Ui.t("live.level.no.score"):String.format(Locale.ROOT,"Siren %.3f  ·  Car Horn %.3f  ·  %.2fs",selectedScore.siren(),selectedScore.horn(),selected/44100.),10,40);
            }else{
                InputLevel.Sample sample=null;for(var row:s.levels())if(row.startFrame()<=selected&&row.endFrame()>=selected)sample=row;
                String text=sample==null?Ui.t("live.level.waiting"):"RMS "+db(sample.rmsDbfs())+" dBFS  ·  Peak "+db(sample.peakDbfs())+" dBFS  ·  "+String.format(Locale.ROOT,"%.2fs",selected/44100.)+(sample.echoSuppressed()?" · "+Ui.t("live.level.gated"):"");
                g.drawString(text,10,40);
            }
            for(int i=0;i<=4;i++){double value=scoresOnly?1-i/4.:-24*i;int yy=y(value);g.setColor(new Color(110,125,140,100));g.drawLine(LEFT,yy,getWidth()-RIGHT,yy);g.setColor(Ui.foreground());g.drawString(String.format(Locale.ROOT,scoresOnly?"%.2f":"%.0f",value),8,yy+4);long frame=s.left()+(s.right()-s.left())*i/4;int xx=x(frame,s);g.drawString(String.format(Locale.ROOT,"%.1fs",frame/44100.),Math.min(getWidth()-50,xx),getHeight()-12);}
            Shape oldClip=g.getClip();g.clipRect(LEFT,TOP,width+1,height+1);
            if(shading.isSelected())for(int i=0;i<s.scores().size();i++){Score row=s.scores().get(i);if(row.active()){long end=i+1<s.scores().size()?s.scores().get(i+1).end():s.right();g.setColor(new Color(220,82,82,25));g.fillRect(x(row.end(),s),TOP,Math.max(1,x(end,s)-x(row.end(),s)),height);}}
            if(scoresOnly){
                g.setStroke(new BasicStroke(1,BasicStroke.CAP_BUTT,BasicStroke.JOIN_MITER,10,new float[]{5,5},0));for(int c=0;c<2;c++){g.setColor(c==0?new Color(67,171,236):new Color(238,156,66));int yy=y(c==0?s.sirenThreshold():s.hornThreshold());g.drawLine(LEFT,yy,getWidth()-RIGHT,yy);}
                g.setStroke(new BasicStroke(1.5f));for(int c=0;c<2;c++){g.setColor(c==0?new Color(67,171,236):new Color(238,156,66));Path2D line=new Path2D.Double();long previous=-1;for(Score row:s.scores()){if(row.end()>s.right())continue;int xx=x(row.end(),s),yy=y(c==0?row.siren():row.horn());if(joins(previous,row.end(),hop))line.lineTo(xx,yy);else{line.moveTo(xx,yy);g.fillOval(xx-2,yy-2,4,4);}previous=row.end();}g.draw(line);}
            }else{
                for(int c=0;c<2;c++){if(c==0&&!rms.isSelected()||c==1&&!peak.isSelected())continue;g.setColor(c==0?new Color(67,171,236):new Color(72,189,147));g.setStroke(new BasicStroke(c==0?1.6f:1));Path2D line=new Path2D.Double();long previous=-1;for(var row:s.levels()){int xx=x(row.endFrame(),s),yy=y(c==0?row.rmsDbfs():row.peakDbfs());if(previous==row.startFrame())line.lineTo(xx,yy);else{line.moveTo(xx,yy);g.fillOval(xx-1,yy-1,3,3);}previous=row.endFrame();}g.draw(line);}
            }
            if(markers.isSelected()){boolean previous=false;for(Score row:s.scores()){if(row.active()&&!previous){g.setColor(new Color(225,83,92));int xx=x(row.end(),s);g.drawLine(xx,TOP,xx,TOP+height);}previous=row.active();}}
            if(!s.levels().isEmpty()||!s.scores().isEmpty()){g.setColor(new Color(180,150,235));g.setStroke(new BasicStroke(1));int xx=x(selected,s);g.drawLine(xx,TOP,xx,TOP+height);}
            g.setClip(oldClip);g.setColor(Ui.foreground());if(scoresOnly)g.drawString(String.format(Locale.ROOT,"Siren ≥ %.2f · Car Horn ≥ %.2f",s.sirenThreshold(),s.hornThreshold()),10,57);else g.drawString(Ui.t("live.level.note"),10,57);g.dispose();
        }
    }
}
