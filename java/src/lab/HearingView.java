package lab;
import javax.swing.*;
import java.awt.*;
import java.awt.event.*;
import java.io.IOException;
import java.util.function.LongConsumer;
import java.util.*;
import java.util.List;

/** Draw only computed values; null is digital silence, never fabricated measurements. */
final class HearingView extends JPanel {
    static final String[] COMPONENTS={"environment","residual","music","cue","final"};
    static final Color[] COLORS={new Color(140,151,167),new Color(65,178,205),new Color(235,172,65),new Color(204,116,230),new Color(78,200,138)};
    final JProgressBar siren=new JProgressBar(0,10000),horn=new JProgressBar(0,10000);
    private final JComboBox<String> unit=new JComboBox<>(new String[]{Ui.t("hear.spl"),Ui.t("hear.dba"),"dBFS"});
    final JCheckBox showMarkers=new JCheckBox(Ui.t("hear.markers"),!Boolean.FALSE.equals(Ui.settings.get("hearing_show_markers"))),showBands=new JCheckBox(Ui.t("hear.bands"),!Boolean.FALSE.equals(Ui.settings.get("hearing_show_bands")));private boolean currentResult;private List<HearingRun.Interval> bands=List.of();
    private final JCheckBox[] visible=new JCheckBox[5];private final JLabel values=new JLabel(" "),dataState=new JLabel(" ");private final Canvas canvas=new Canvas();
    final SavedScorePlot savedScores=new SavedScorePlot();final JSplitPane graphSplit;private LongConsumer seek=frame->{};
    private HearingRun.Bundle bundle;private int mode=4;private long position;private final double[][] ranges={{-20,100},{-20,100},{-140,0}};
    HearingView(){
        super(new BorderLayout(5,5));JPanel top=new JPanel(new GridLayout(0,1));top.add(new JLabel(Ui.t("hear.chart.title")));top.add(Ui.note("hear.not.calibrated"));JPanel controls=new JPanel(new FlowLayout(FlowLayout.LEFT,5,0));controls.add(unit);
        for(int i=0;i<5;i++){visible[i]=new JCheckBox(Ui.t("hear.curve."+COMPONENTS[i]),true);visible[i].setForeground(COLORS[i]);visible[i].addActionListener(e->canvas.repaint());controls.add(visible[i]);}top.add(controls);top.add(Main.row(showMarkers,showBands));top.add(dataState);add(top,BorderLayout.NORTH);JPanel levels=new JPanel(new BorderLayout());levels.setMinimumSize(new Dimension(350,160));levels.add(canvas,BorderLayout.CENTER);values.setBorder(BorderFactory.createEmptyBorder(3,12,8,8));levels.add(values,BorderLayout.SOUTH);graphSplit=new JSplitPane(JSplitPane.VERTICAL_SPLIT,levels,savedScores);graphSplit.setBorder(null);graphSplit.setContinuousLayout(true);graphSplit.setDividerSize(8);graphSplit.setResizeWeight(.62);add(graphSplit,BorderLayout.CENTER);graphSplit.addHierarchyListener(new HierarchyListener(){private boolean initialized;public void hierarchyChanged(HierarchyEvent e){if(!initialized&&graphSplit.isShowing()){initialized=true;SwingUtilities.invokeLater(()->graphSplit.setDividerLocation(.62));}}});unit.addActionListener(e->refreshValues());
        for(JCheckBox option:new JCheckBox[]{showMarkers,showBands})option.addActionListener(e->{savedScores.overlays(showMarkers.isSelected(),showBands.isSelected());Ui.settings.put("hearing_show_markers",showMarkers.isSelected());Ui.settings.put("hearing_show_bands",showBands.isSelected());Ui.save();canvas.repaint();});savedScores.overlays(showMarkers.isSelected(),showBands.isSelected());
        for(JProgressBar bar:new JProgressBar[]{siren,horn}){bar.setStringPainted(true);bar.setPreferredSize(new Dimension(200,19));}scores(null,null);
    }
    JPanel scoreIndicators(){return Main.row(new JLabel(Ui.t("hear.raw.scores")),siren,horn);}
    void current(boolean value){currentResult=value;String mode="fixed";if(bundle!=null&&bundle.report().get("music_control") instanceof Map<?,?> control)mode=Objects.toString(control.get("mode"),"fixed");dataState.setText(bundle==null?" ":Ui.t(value?"hear.current":"hear.previous")+" · "+Ui.t("hear.duck."+mode));}
    void theme(){for(int i=0;i<5;i++)visible[i].setForeground(COLORS[i]);savedScores.theme();current(currentResult);refreshValues();}
    void onSeek(LongConsumer listener){seek=listener;savedScores.onSeek(listener);}
    JComponent levelCanvas(){return canvas;}long cursorFrame(){return position;}
    void load(HearingRun.Bundle value)throws IOException{List<HearingRun.Interval> savedBands=HearingRun.warningIntervals(value);savedScores.load(value);bundle=value;bands=savedBands;position=0;current(false);calculateRanges();refreshValues();}
    void mode(int index){mode=index;refreshValues();}
    void position(long frame){position=Math.max(0,bundle==null?0:Math.min(bundle.frames(),frame));savedScores.position(position);refreshValues();}
    void scores(Double a,Double b){siren.setValue(a==null?0:(int)Math.round(a*10000));horn.setValue(b==null?0:(int)Math.round(b*10000));siren.setString(a==null?"Siren —":String.format(Locale.ROOT,"Siren %.4f",a));horn.setString(b==null?"Car Horn —":String.format(Locale.ROOT,"Car Horn %.4f",b));}
    void replayScores(){SavedScorePlot.Sample sample=savedScores.sampleAt(position);scores(sample==null?null:sample.siren(),sample==null?null:sample.horn());}
    @SuppressWarnings("unchecked") private void calculateRanges(){for(int u=0;u<3;u++){double low=u==2?-85:15,high=u==2?0:95;String key=new String[]{"spl","dba","dbfs"}[u];for(Object modeData:(List<?>)bundle.timeline().get("modes"))for(Object data:((Map<?,?>)modeData).values())if(data instanceof Map<?,?> map)for(Object value:(List<?>)map.get(key))if(value instanceof Number n){low=Math.min(low,Math.floor(n.doubleValue()/10)*10);high=Math.max(high,Math.ceil(n.doubleValue()/10)*10);}ranges[u][0]=Math.max(low,u==2?-140:-20);ranges[u][1]=Math.max(high,ranges[u][0]+20);}}
    double factor(){if(bundle==null||mode!=4)return 1;List<?> list=(List<?>)bundle.timeline().get("gain_mean");return ((Number)list.get(Math.min(list.size()-1,(int)(position/11025)))).doubleValue();}
    boolean atEnd(){return bundle!=null&&position>=bundle.frames();}
    String phaseKey(){if(atEnd())return "hear.finished";if(bundle!=null&&mode==4&&bundle.timeline().get("warning_intervals") instanceof List<?>){for(var band:bands)if(position>=band.start()&&position<band.end())return "hear.ducked";return factor()<.999?"hear.restoring":"hear.steady";}double gain=factor();return gain<=.51?"hear.ducked":gain<.999?"hear.restoring":"hear.steady";}
    private String unitKey(){return new String[]{"spl","dba","dbfs"}[unit.getSelectedIndex()];}
    @SuppressWarnings("unchecked") private List<?> curve(String component){if(bundle==null)return List.of();Map<String,Object> data=(Map<String,Object>)((List<?>)bundle.timeline().get("modes")).get(mode);Object value=data.get(component);return value instanceof Map<?,?> map?(List<?>)map.get(unitKey()):List.of();}
    private static String number(Object value){return value instanceof Number n?String.format(Locale.ROOT,"%.1f",n.doubleValue()):"−∞";}
    private void refreshValues(){
        if(bundle==null){values.setText(Ui.t("hear.no.data"));canvas.repaint();return;}int index=Math.min(((List<?>)bundle.timeline().get("time_seconds")).size()-1,(int)(position/11025));StringBuilder html=new StringBuilder("<html>");
        for(int i=0;i<5;i++){List<?> line=curve(COMPONENTS[i]);html.append(Ui.t("hear.curve."+COMPONENTS[i])).append(": ").append(line.isEmpty()?"—":number(line.get(index))).append(" · ");}html.append("<br>").append(Ui.t("hear.cursor")).append(String.format(Locale.ROOT," %.2f / %.2f s",position/44100.,bundle.frames()/44100.)).append(" · ").append(unit.getSelectedItem()).append("</html>");values.setText(html.toString());canvas.repaint();
    }
    private final class Canvas extends JPanel {
        Canvas(){setPreferredSize(new Dimension(640,300));setMinimumSize(new Dimension(350,90));MouseAdapter input=new MouseAdapter(){private boolean dragging;private void move(MouseEvent e){if(bundle!=null)seek.accept(HearingTimeAxis.frame(e.getX(),bundle.frames(),getWidth()));}public void mousePressed(MouseEvent e){dragging=SwingUtilities.isLeftMouseButton(e)&&e.getY()>=30&&e.getY()<=getHeight()-40;if(dragging)move(e);}public void mouseDragged(MouseEvent e){if(dragging)move(e);}public void mouseReleased(MouseEvent e){if(dragging)move(e);dragging=false;}};addMouseListener(input);addMouseMotionListener(input);setCursor(Cursor.getPredefinedCursor(Cursor.CROSSHAIR_CURSOR));}
        @Override protected void paintComponent(Graphics raw){super.paintComponent(raw);Graphics2D g=(Graphics2D)raw.create();g.setRenderingHint(RenderingHints.KEY_ANTIALIASING,RenderingHints.VALUE_ANTIALIAS_ON);int left=HearingTimeAxis.LEFT,right=HearingTimeAxis.end(getWidth()),top=30,bottom=Math.max(31,getHeight()-40);g.setColor(Ui.chartBackground());g.fillRect(left,top,Math.max(1,right-left),Math.max(1,bottom-top));
            if(bundle==null){g.setColor(Ui.foreground());g.drawString(Ui.t("hear.no.data"),left+10,top+35);g.dispose();return;}
            double min=ranges[unit.getSelectedIndex()][0],max=ranges[unit.getSelectedIndex()][1],duration=bundle.frames()/44100.;
            if(showBands.isSelected()){g.setColor(new Color(220,150,60,30));for(var band:bands){int start=HearingTimeAxis.x(band.start(),bundle.frames(),getWidth()),end=HearingTimeAxis.x(band.end(),bundle.frames(),getWidth());g.fillRect(start,top,Math.max(1,end-start),bottom-top);}}
            for(int i=0;i<=5;i++){int y=top+(bottom-top)*i/5;g.setColor(new Color(110,125,140,90));g.drawLine(left,y,right,y);g.setColor(Ui.foreground());g.drawString(String.format(Locale.ROOT,"%.0f",max-(max-min)*i/5),8,y+4);int x=HearingTimeAxis.x(Math.round(bundle.frames()*i/5.),bundle.frames(),getWidth());g.drawString(String.format(Locale.ROOT,"%.1fs",duration*i/5),Math.max(left,x-16),bottom+22);}
            for(int c:new int[]{0,1,2,4,3})if(visible[c].isSelected()){List<?> points=curve(COMPONENTS[c]);g.setColor(COLORS[c]);g.setStroke(new BasicStroke(c==4?2.3f:1.3f));int px=0,py=0;boolean prior=false;for(int i=0;i<points.size();i++){Object point=points.get(i);if(!(point instanceof Number n)){prior=false;continue;}int x=HearingTimeAxis.x(Math.round(((Number)((List<?>)bundle.timeline().get("time_seconds")).get(i)).doubleValue()*44100),bundle.frames(),getWidth()),y=top+(int)((max-Math.max(min,n.doubleValue()))/(max-min)*(bottom-top));if(prior)g.drawLine(px,py,x,y);if(c==3||!prior)g.fillOval(x-2,y-2,4,4);prior=true;px=x;py=y;}}
            if(showMarkers.isSelected()){g.setColor(new Color(223,113,113));for(Object cue:(List<?>)bundle.timeline().get("cue_frames")){int x=HearingTimeAxis.x(((Number)cue).longValue(),bundle.frames(),getWidth());g.drawLine(x,top,x,bottom);g.fillPolygon(new int[]{x-4,x+4,x},new int[]{top,top,top+7},3);}}
            int cursor=HearingTimeAxis.x(position,bundle.frames(),getWidth());g.setColor(Ui.foreground());g.setStroke(new BasicStroke(1));g.drawLine(cursor,top,cursor,bottom);g.drawString(unit.getSelectedItem().toString(),left,18);g.dispose();
        }
    }
}
