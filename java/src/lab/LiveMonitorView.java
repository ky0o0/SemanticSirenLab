package lab;

import javax.swing.*;
import java.awt.*;
import java.awt.event.*;
import java.awt.geom.Path2D;
import java.util.*;
import java.util.List;

/** Shared input-frame timeline; scalar levels only in a bounded in-memory history. No recording. */
final class LiveMonitorView extends JPanel {
    static final long RATE=44100,HISTORY=RATE*60,SPAN=RATE*30;
    record Score(long end,double siren,double horn,boolean active,boolean cue){}
    record MusicSample(long endFrame,double dbfs){}
    record Snapshot(List<InputLevel.Sample> levels,List<Score> scores,long left,long right,long cursor,double sirenThreshold,double hornThreshold,List<MusicSample> music){
        Snapshot(List<InputLevel.Sample> levels,List<Score> scores,long left,long right,long cursor,double sirenThreshold,double hornThreshold){this(levels,scores,left,right,cursor,sirenThreshold,hornThreshold,List.of());}
    }
    private final ArrayDeque<InputLevel.Sample> levels=new ArrayDeque<>();private final ArrayDeque<Score> scores=new ArrayDeque<>();private final ArrayDeque<MusicSample> music=new ArrayDeque<>();private static final Color MUSIC_COLOR=new Color(190,125,60);
    private long cursor=-1,generation=-1;private double sirenThreshold=.2,hornThreshold=.2;
    private volatile Snapshot display=new Snapshot(List.of(),List.of(),0,RATE*5,-1,.2,.2);
    private final JCheckBox rms=new JCheckBox(Ui.t("live.level.rms"),true),peak=new JCheckBox(Ui.t("live.level.peak"),true),musicBox=new JCheckBox(Ui.t("live.level.music"),true),markers=new JCheckBox(Ui.t("live.level.markers"),true),shading=new JCheckBox(Ui.t("live.level.shading"),true);
    private final Plot levelPlot=new Plot(false),scorePlot=new Plot(true);
    private final JSplitPane split=new JSplitPane(JSplitPane.VERTICAL_SPLIT,levelPlot,scorePlot);
    LiveMonitorView(){
        super(new BorderLayout(4,4));JButton follow=new JButton(Ui.t("live.level.follow"));follow.addActionListener(e->{synchronized(this){cursor=-1;}refresh();});
        JPanel options=Main.row(rms,peak,musicBox,markers,shading,follow);add(options,BorderLayout.NORTH);add(split,BorderLayout.CENTER);
        split.setResizeWeight(.65);split.setContinuousLayout(true);split.setOneTouchExpandable(true);
        split.addComponentListener(new ComponentAdapter(){private boolean initialized;public void componentResized(ComponentEvent e){if(!initialized&&split.getHeight()>300){initialized=true;split.setDividerLocation(.65);}}});
        for(JCheckBox option:new JCheckBox[]{rms,peak,musicBox,markers,shading})option.addActionListener(e->refresh());setPreferredSize(new Dimension(650,560));
    }
    synchronized void level(InputLevel.Sample sample){
        if(!levels.isEmpty()&&sample.endFrame()<=levels.getLast().endFrame())return;
        levels.addLast(sample);long cutoff=sample.endFrame()-HISTORY;
        while(!levels.isEmpty()&&(levels.getFirst().endFrame()<cutoff||levels.size()>3100))levels.removeFirst();
        trimScores(cutoff);
    }
    synchronized void level(InputLevel.Sample sample,long run){if(run==generation)level(sample);}
    /** Post-gain music output level aligned to the input clock; negative infinity (not playing) breaks the line instead of drawing a fake floor. */
    synchronized void music(long endFrame,double dbfs){
        if(!music.isEmpty()&&endFrame<=music.getLast().endFrame())return;
        music.addLast(new MusicSample(endFrame,dbfs));long cutoff=endFrame-HISTORY;
        while(!music.isEmpty()&&(music.getFirst().endFrame()<cutoff||music.size()>3100))music.removeFirst();
    }
    synchronized void music(long endFrame,double dbfs,long run){if(run==generation)music(endFrame,dbfs);}
    void begin(long run){synchronized(this){generation=run;levels.clear();scores.clear();music.clear();cursor=-1;}refresh();}
    synchronized void add(double siren,double horn,long end,boolean active,boolean cue){
        if(!scores.isEmpty()&&end<=scores.getLast().end())return;
        scores.addLast(new Score(end,siren,horn,active,cue));trimScores(end-HISTORY);
    }
    private void trimScores(long cutoff){while(!scores.isEmpty()&&(scores.getFirst().end()<cutoff||scores.size()>160))scores.removeFirst();}
    void thresholds(double siren,double horn){synchronized(this){sirenThreshold=siren;hornThreshold=horn;}refresh();}
    void clear(){synchronized(this){levels.clear();scores.clear();music.clear();cursor=-1;}refresh();}
    private void refresh(){
        synchronized(this){
            // Captured frames, not artificially padded file contexts, define the visible end.
            long end=!levels.isEmpty()?levels.getLast().endFrame():!scores.isEmpty()?scores.getLast().end():0;
            long left=Math.max(0,end-SPAN),right=Math.max(RATE*5,end);if(cursor>=0)cursor=Math.max(left,Math.min(end,cursor));
            List<Score> naturalScores=levels.isEmpty()?List.copyOf(scores):scores.stream().filter(row->row.end()<=end).toList();
            display=new Snapshot(List.copyOf(levels),naturalScores,left,right,cursor,sirenThreshold,hornThreshold,List.copyOf(music));
        }
        repaint();
    }
    Snapshot snapshot(){return display;}
    static String db(double value){return Double.isInfinite(value)&&value<0?"−∞":String.format(Locale.ROOT,"%.1f",value);}
    private final class Plot extends JPanel {
        private final boolean scoresOnly;private static final int LEFT=58,RIGHT=18,TOP=65,BOTTOM=36;
        Plot(boolean score){scoresOnly=score;setMinimumSize(new Dimension(220,150));MouseAdapter pointer=new MouseAdapter(){
            private void select(MouseEvent e){Snapshot s=display;double t=Math.max(0,Math.min(1,(e.getX()-LEFT)/(double)Math.max(1,getWidth()-LEFT-RIGHT)));synchronized(LiveMonitorView.this){cursor=Math.round(s.left()+t*(s.right()-s.left()));}refresh();}
            public void mousePressed(MouseEvent e){select(e);}public void mouseDragged(MouseEvent e){select(e);}
        };addMouseListener(pointer);addMouseMotionListener(pointer);}
        private int x(long frame,Snapshot s){return LEFT+(int)Math.round((frame-s.left())*(getWidth()-LEFT-RIGHT)/(double)Math.max(1,s.right()-s.left()));}
        private int y(double value){double normalized=scoresOnly?Math.max(0,Math.min(1,value)):(Math.max(-96,Math.min(0,value))+96)/96.;return TOP+(int)Math.round((1-normalized)*Math.max(1,getHeight()-TOP-BOTTOM));}
        protected void paintComponent(Graphics raw){
            super.paintComponent(raw);Snapshot s=display;Graphics2D g=(Graphics2D)raw.create();g.setRenderingHint(RenderingHints.KEY_ANTIALIASING,RenderingHints.VALUE_ANTIALIAS_ON);g.setColor(Ui.chartBackground());g.fillRect(0,0,getWidth(),getHeight());
            int width=Math.max(1,getWidth()-LEFT-RIGHT),height=Math.max(1,getHeight()-TOP-BOTTOM);long selected=s.cursor()<0?(s.levels().isEmpty()?s.right():s.levels().get(s.levels().size()-1).endFrame()):s.cursor();
            g.setColor(Ui.foreground());g.drawString(Ui.t(scoresOnly?"live.level.scores":"live.level.title"),10,19);
            if(scoresOnly){Score selectedScore=null;for(Score row:s.scores())if(row.end()<=selected&&selected-row.end()<WarningBackend.HOP)selectedScore=row;
                g.drawString(selectedScore==null?Ui.t("live.level.no.score"):String.format(Locale.ROOT,"Siren %.3f  ·  Car Horn %.3f  ·  %.2fs",selectedScore.siren(),selectedScore.horn(),selected/44100.),10,40);
            }else{
                InputLevel.Sample sample=null;for(var row:s.levels())if(row.startFrame()<=selected&&row.endFrame()>=selected)sample=row;
                String text=sample==null?Ui.t("live.level.waiting"):"RMS "+db(sample.rmsDbfs())+" dBFS  ·  Peak "+db(sample.peakDbfs())+" dBFS  ·  "+String.format(Locale.ROOT,"%.2fs",selected/44100.)+(sample.echoSuppressed()?" · "+Ui.t("live.level.gated"):"");
                if(sample!=null&&musicBox.isSelected()){MusicSample m=null;for(var row:s.music())if(row.endFrame()==sample.endFrame())m=row;if(m!=null)text+=" · "+Ui.t("live.level.music.short")+" "+db(m.dbfs())+" dBFS";}
                g.drawString(text,10,40);
            }
            for(int i=0;i<=4;i++){double value=scoresOnly?1-i/4.:-24*i;int yy=y(value);g.setColor(new Color(110,125,140,100));g.drawLine(LEFT,yy,getWidth()-RIGHT,yy);g.setColor(Ui.foreground());g.drawString(String.format(Locale.ROOT,scoresOnly?"%.2f":"%.0f",value),8,yy+4);long frame=s.left()+(s.right()-s.left())*i/4;int xx=x(frame,s);g.drawString(String.format(Locale.ROOT,"%.1fs",frame/44100.),Math.min(getWidth()-50,xx),getHeight()-12);}
            Shape oldClip=g.getClip();g.clipRect(LEFT,TOP,width+1,height+1);
            if(shading.isSelected())for(int i=0;i<s.scores().size();i++){Score row=s.scores().get(i);if(row.active()){long end=i+1<s.scores().size()?s.scores().get(i+1).end():s.right();g.setColor(new Color(220,82,82,25));g.fillRect(x(row.end(),s),TOP,Math.max(1,x(end,s)-x(row.end(),s)),height);}}
            if(scoresOnly){
                g.setStroke(new BasicStroke(1,BasicStroke.CAP_BUTT,BasicStroke.JOIN_MITER,10,new float[]{5,5},0));for(int c=0;c<2;c++){g.setColor(c==0?new Color(67,171,236):new Color(238,156,66));int yy=y(c==0?s.sirenThreshold():s.hornThreshold());g.drawLine(LEFT,yy,getWidth()-RIGHT,yy);}
                g.setStroke(new BasicStroke(1.5f));for(int c=0;c<2;c++){g.setColor(c==0?new Color(67,171,236):new Color(238,156,66));Path2D line=new Path2D.Double();long previous=-1;for(Score row:s.scores()){if(row.end()>s.right())continue;int xx=x(row.end(),s),yy=y(c==0?row.siren():row.horn());if(previous>=0&&row.end()-previous==WarningBackend.HOP)line.lineTo(xx,yy);else{line.moveTo(xx,yy);g.fillOval(xx-2,yy-2,4,4);}previous=row.end();}g.draw(line);}
            }else{
                for(int c=0;c<2;c++){if(c==0&&!rms.isSelected()||c==1&&!peak.isSelected())continue;g.setColor(c==0?new Color(67,171,236):new Color(72,189,147));g.setStroke(new BasicStroke(c==0?1.6f:1));Path2D line=new Path2D.Double();long previous=-1;for(var row:s.levels()){int xx=x(row.endFrame(),s),yy=y(c==0?row.rmsDbfs():row.peakDbfs());if(previous==row.startFrame())line.lineTo(xx,yy);else{line.moveTo(xx,yy);g.fillOval(xx-1,yy-1,3,3);}previous=row.endFrame();}g.draw(line);}
                if(musicBox.isSelected()){g.setColor(MUSIC_COLOR);g.setStroke(new BasicStroke(1.6f));Path2D musicLine=new Path2D.Double();boolean open=false;for(MusicSample row:s.music()){if(!Double.isFinite(row.dbfs())){open=false;continue;}int xx=x(row.endFrame(),s),yy=y(row.dbfs());if(open)musicLine.lineTo(xx,yy);else{musicLine.moveTo(xx,yy);open=true;}}g.draw(musicLine);}
            }
            if(markers.isSelected()){boolean previous=false;for(Score row:s.scores()){if(row.active()&&!previous){g.setColor(new Color(225,83,92));int xx=x(row.end(),s);g.drawLine(xx,TOP,xx,TOP+height);}previous=row.active();}}
            if(!s.levels().isEmpty()||!s.scores().isEmpty()){g.setColor(new Color(180,150,235));g.setStroke(new BasicStroke(1));int xx=x(selected,s);g.drawLine(xx,TOP,xx,TOP+height);}
            g.setClip(oldClip);g.setColor(Ui.foreground());if(scoresOnly)g.drawString(String.format(Locale.ROOT,"Siren ≥ %.2f · Car Horn ≥ %.2f",s.sirenThreshold(),s.hornThreshold()),10,57);else g.drawString(Ui.t("live.level.note"),10,57);g.dispose();
        }
    }
}
