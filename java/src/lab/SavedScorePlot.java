package lab;
import javax.swing.*;
import java.awt.*;
import java.awt.event.*;
import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.util.List;
import java.util.function.LongConsumer;

/** Entire saved model trace on the same file timeline as the pressure plot. */
final class SavedScorePlot extends JPanel {
    record Sample(long contextEnd,long availableFrame,double siren,double horn){}
    private static final Color SIREN=new Color(67,171,236),HORN=new Color(238,156,66);
    final Canvas canvas=new Canvas();private final JLabel title=new JLabel(),legend=new JLabel(),current=new JLabel(" ");
    private List<Sample> samples=List.of();private List<Long> cues=List.of();private long frames,environmentFrames,position;private double sirenThreshold,hornThreshold;
    private LongConsumer seek=frame->{};
    SavedScorePlot(){
        super(new BorderLayout(0,1));JPanel header=new JPanel(new GridLayout(0,1));header.add(title);header.add(legend);add(header,BorderLayout.NORTH);add(canvas,BorderLayout.CENTER);current.setBorder(BorderFactory.createEmptyBorder(2,55,3,0));add(current,BorderLayout.SOUTH);setMinimumSize(new Dimension(350,160));setPreferredSize(new Dimension(640,230));theme();
    }
    @SuppressWarnings("unchecked") void load(HearingRun.Bundle bundle)throws IOException{
        Map<String,Object> base=(Map<String,Object>)Json.parse(Files.readString(bundle.directory().resolve("render.json")));
        if(!(base.get("environment_frames") instanceof Number n)||!(base.get("settings") instanceof Map<?,?> settings))throw new IOException("Saved detector extent/settings missing");
        long extent=n.longValue();if(extent<=0||extent>bundle.frames())throw new IOException("Invalid saved detector extent");
        double st=threshold(settings,"siren"),ht=threshold(settings,"horn");
        List<Sample> result=new ArrayList<>();Path csv=bundle.directory().resolve("scores.csv");if(Files.size(csv)>5_000_000)throw new IOException("Saved scores too large");
        try(BufferedReader reader=Files.newBufferedReader(csv)){
            String first=reader.readLine();if(first==null)throw new IOException("Missing score columns");List<String> columns=Arrays.asList(first.replace("\uFEFF","").split(","));int ci=columns.indexOf("context_end_frame"),fi=columns.indexOf("decision_frame"),si=columns.indexOf("siren_score"),hi=columns.indexOf("horn_score");if(Math.min(Math.min(ci,fi),Math.min(si,hi))<0)throw new IOException("Required score columns missing");
            String line;long previousContext=-1,previousFrame=-1;int total=0;
            while((line=reader.readLine())!=null){if(line.isBlank())continue;String[] row=line.split(",",-1);if(row.length!=columns.size())throw new IOException("Incomplete saved score row");
                try{long context=Long.parseLong(row[ci]),available=Long.parseLong(row[fi]);double a=Double.parseDouble(row[si]),b=Double.parseDouble(row[hi]);if(context<=previousContext||available<previousFrame||available<context||!valid(a)||!valid(b))throw new IOException("Invalid score ordering/value");previousContext=context;previousFrame=available;total++;
                    // Exclude zero-padded contexts and results delivered after the real input ended.
                    if(context<=extent&&available<=extent)result.add(new Sample(context,available,a,b));
                }catch(NumberFormatException invalid){throw new IOException("Invalid saved score number",invalid);}
            }
            if(!(bundle.report().get("actual_AI_windows") instanceof Number count)||count.intValue()!=total)throw new IOException("Saved score count mismatch");
        }
        ArrayList<Long> events=new ArrayList<>();for(Object value:(List<?>)bundle.timeline().get("cue_frames")){long frame=((Number)value).longValue();if(frame<0||frame>bundle.frames())throw new IOException("Invalid saved warning marker");events.add(frame);}
        List<HearingRun.Interval> savedBands=HearingRun.warningIntervals(bundle);frames=bundle.frames();bands=savedBands;environmentFrames=extent;sirenThreshold=st;hornThreshold=ht;samples=List.copyOf(result);cues=List.copyOf(events);position=0;theme();position(0);
    }
    private List<HearingRun.Interval> bands=List.of();private boolean showMarkers=true,showBands=true;
    void overlays(boolean markers,boolean shaded){showMarkers=markers;showBands=shaded;canvas.repaint();}
    private static boolean valid(double value){return Double.isFinite(value)&&value>=0&&value<=1;}
    private static double threshold(Map<?,?> settings,String key)throws IOException{if(!(settings.get(key) instanceof Number n)||!valid(n.doubleValue()))throw new IOException("Missing saved threshold");return n.doubleValue();}
    void onSeek(LongConsumer listener){seek=listener;}
    void position(long frame){position=Math.max(0,Math.min(frames,frame));Sample point=sampleAt(position);current.setText(point==null?Ui.t("hear.score.no.sample"):String.format(Locale.ROOT,"Siren %.4f · Car Horn %.4f · %.3f s",point.siren(),point.horn(),point.availableFrame()/44100.));canvas.repaint();}
    Sample sampleAt(long frame){if(samples.isEmpty()||frame<samples.get(0).availableFrame()||frame>samples.get(samples.size()-1).availableFrame()||frame>environmentFrames)return null;Sample last=null;for(Sample sample:samples){if(sample.availableFrame()>frame)break;last=sample;}return last;}
    List<Sample> savedSamples(){return samples;}long environmentFrames(){return environmentFrames;}long cursorFrame(){return position;}
    double threshold(int index){return index==0?sirenThreshold:hornThreshold;}
    void theme(){title.setText(Ui.t("hear.score.title"));legend.setText(samples.isEmpty()?Ui.t("hear.score.wait"):"<html>"+String.format(Ui.t("hear.score.thresholds"),sirenThreshold,hornThreshold).replace("Siren","<font color='#43abec'>Siren</font>").replace("Car Horn","<font color='#ee9c42'>Car Horn</font>")+"</html>");position(position);}
    final class Canvas extends JPanel {
        private boolean dragging;
        Canvas(){setPreferredSize(new Dimension(640,170));setMinimumSize(new Dimension(350,85));MouseAdapter input=new MouseAdapter(){
            private void move(MouseEvent e){if(frames>0)seek.accept(HearingTimeAxis.frame(e.getX(),frames,getWidth()));}
            public void mousePressed(MouseEvent e){dragging=SwingUtilities.isLeftMouseButton(e)&&e.getY()>=20&&e.getY()<=getHeight()-34;if(dragging)move(e);}
            public void mouseDragged(MouseEvent e){if(dragging)move(e);}
            public void mouseReleased(MouseEvent e){if(dragging)move(e);dragging=false;}
        };addMouseListener(input);addMouseMotionListener(input);setCursor(Cursor.getPredefinedCursor(Cursor.CROSSHAIR_CURSOR));}
        protected void paintComponent(Graphics raw){super.paintComponent(raw);Graphics2D g=(Graphics2D)raw.create();g.setRenderingHint(RenderingHints.KEY_ANTIALIASING,RenderingHints.VALUE_ANTIALIAS_ON);int left=HearingTimeAxis.LEFT,right=HearingTimeAxis.end(getWidth()),top=20,bottom=Math.max(top+1,getHeight()-34);g.setColor(Ui.chartBackground());g.fillRect(left,top,right-left,bottom-top);
            for(int i=0;i<=4;i++){int y=top+(bottom-top)*i/4;g.setColor(new Color(110,125,140,85));g.drawLine(left,y,right,y);g.setColor(Ui.foreground());g.drawString(String.format(Locale.ROOT,"%.2f",1-i/4.),6,y+4);}
            if(frames<=0){g.setColor(Ui.foreground());g.drawString(Ui.t("hear.score.wait"),left+8,top+28);g.dispose();return;}
            if(showBands){g.setColor(new Color(220,150,60,30));for(var band:bands){int start=HearingTimeAxis.x(band.start(),frames,getWidth()),end=HearingTimeAxis.x(band.end(),frames,getWidth());g.fillRect(start,top,Math.max(1,end-start),bottom-top);}}int eof=HearingTimeAxis.x(environmentFrames,frames,getWidth());g.setColor(new Color(110,125,140,18));g.fillRect(eof,top,right-eof,bottom-top);
            for(int i=0;i<=5;i++){int x=HearingTimeAxis.x(Math.round(frames*i/5.),frames,getWidth());g.setColor(Ui.foreground());g.drawString(String.format(Locale.ROOT,"%.1fs",frames/44100.*i/5),Math.max(left,x-16),bottom+22);}
            Stroke solid=g.getStroke();for(int target=0;target<2;target++){g.setColor(target==0?SIREN:HORN);g.setStroke(new BasicStroke(1,0,0,10,new float[]{5,5},target*5));int y=top+(int)Math.round((1-threshold(target))*(bottom-top));g.drawLine(left,y,eof,y);g.setStroke(new BasicStroke(1.7f));Sample previous=null;for(Sample sample:samples){int x=HearingTimeAxis.x(sample.availableFrame(),frames,getWidth()),sy=top+(int)Math.round((1-(target==0?sample.siren():sample.horn()))*(bottom-top));if(previous!=null&&sample.contextEnd()-previous.contextEnd()==WarningBackend.HOP){int px=HearingTimeAxis.x(previous.availableFrame(),frames,getWidth()),py=top+(int)Math.round((1-(target==0?previous.siren():previous.horn()))*(bottom-top));g.drawLine(px,py,x,sy);}else g.fillOval(x-2,sy-2,4,4);previous=sample;}}
            g.setStroke(solid);g.setColor(new Color(223,113,113));for(long frame:showMarkers?cues:List.<Long>of()){int x=HearingTimeAxis.x(frame,frames,getWidth());g.drawLine(x,top,x,bottom);g.fillPolygon(new int[]{x-3,x+3,x},new int[]{top,top,top+6},3);}
            g.setColor(Ui.foreground());g.drawLine(eof,top,eof,bottom);if(right-eof>155)g.drawString(Ui.t("hear.score.unmeasured"),eof+10,bottom-10);int cursor=HearingTimeAxis.x(position,frames,getWidth());g.drawLine(cursor,top,cursor,bottom);g.dispose();
        }
    }
}
