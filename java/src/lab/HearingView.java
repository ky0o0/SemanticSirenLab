package lab;
import javax.swing.*;
import java.awt.*;
import java.util.*;
import java.util.List;

/** Draw only computed values; null is digital silence, never fabricated measurements. */
final class HearingView extends JPanel {
    static final String[] COMPONENTS={"environment","residual","music","cue","final"};
    static final Color[] COLORS={new Color(140,151,167),new Color(65,178,205),new Color(235,172,65),new Color(204,116,230),new Color(78,200,138)};
    final JProgressBar siren=new JProgressBar(0,10000),horn=new JProgressBar(0,10000);
    private final JComboBox<String> unit=new JComboBox<>(new String[]{Ui.t("hear.spl"),Ui.t("hear.dba"),"dBFS"});
    private final JCheckBox[] visible=new JCheckBox[5];private final JLabel values=new JLabel(" "),dataState=new JLabel(" ");private final Canvas canvas=new Canvas();
    private HearingRun.Bundle bundle;private int mode=4;private long position;
    HearingView(){
        super(new BorderLayout(5,5));JPanel top=new JPanel(new GridLayout(0,1));top.add(new JLabel(Ui.t("hear.chart.title")));top.add(Ui.note("hear.not.calibrated"));JPanel controls=new JPanel(new FlowLayout(FlowLayout.LEFT,5,0));controls.add(unit);
        for(int i=0;i<5;i++){visible[i]=new JCheckBox(Ui.t("hear.curve."+COMPONENTS[i]),true);visible[i].setForeground(COLORS[i]);visible[i].addActionListener(e->canvas.repaint());controls.add(visible[i]);}top.add(controls);top.add(dataState);add(top,BorderLayout.NORTH);add(canvas,BorderLayout.CENTER);values.setBorder(BorderFactory.createEmptyBorder(3,12,8,8));add(values,BorderLayout.SOUTH);unit.addActionListener(e->refreshValues());
        for(JProgressBar bar:new JProgressBar[]{siren,horn}){bar.setStringPainted(true);bar.setPreferredSize(new Dimension(200,19));}scores(null,null);
    }
    JPanel scoreIndicators(){return Main.row(new JLabel(Ui.t("hear.raw.scores")),siren,horn);}
    void current(boolean value){dataState.setText(bundle==null?" ":Ui.t(value?"hear.current":"hear.previous"));}
    void theme(){for(int i=0;i<5;i++)visible[i].setForeground(COLORS[i]);canvas.repaint();}
    void load(HearingRun.Bundle value){bundle=value;position=0;refreshValues();}
    void mode(int index){mode=index;refreshValues();}
    void position(long frame){position=Math.max(0,bundle==null?0:Math.min(bundle.frames(),frame));refreshValues();}
    void scores(Double a,Double b){siren.setValue(a==null?0:(int)Math.round(a*10000));horn.setValue(b==null?0:(int)Math.round(b*10000));siren.setString(a==null?"Siren —":String.format(Locale.ROOT,"Siren %.4f",a));horn.setString(b==null?"Car Horn —":String.format(Locale.ROOT,"Car Horn %.4f",b));}
    @SuppressWarnings("unchecked") void replayScores(){if(bundle==null){scores(null,null);return;}Map<String,Object> last=null;for(Object item:(List<?>)bundle.timeline().get("scores")){Map<String,Object> row=(Map<String,Object>)item;if(((Number)row.get("frame")).longValue()>position)break;last=row;}scores(last==null?null:((Number)last.get("siren")).doubleValue(),last==null?null:((Number)last.get("horn")).doubleValue());}
    double factor(){if(bundle==null||mode!=4)return 1;List<?> list=(List<?>)bundle.timeline().get("gain_mean");return ((Number)list.get(Math.min(list.size()-1,(int)(position/11025)))).doubleValue();}
    private String unitKey(){return new String[]{"spl","dba","dbfs"}[unit.getSelectedIndex()];}
    @SuppressWarnings("unchecked") private List<?> curve(String component){if(bundle==null)return List.of();Map<String,Object> data=(Map<String,Object>)((List<?>)bundle.timeline().get("modes")).get(mode);Object value=data.get(component);return value instanceof Map<?,?> map?(List<?>)map.get(unitKey()):List.of();}
    private static String number(Object value){return value instanceof Number n?String.format(Locale.ROOT,"%.1f",n.doubleValue()):"−∞";}
    private void refreshValues(){
        if(bundle==null){values.setText(Ui.t("hear.no.data"));canvas.repaint();return;}int index=Math.min(((List<?>)bundle.timeline().get("time_seconds")).size()-1,(int)(position/11025));StringBuilder html=new StringBuilder("<html>");
        for(int i=0;i<5;i++){List<?> line=curve(COMPONENTS[i]);html.append(Ui.t("hear.curve."+COMPONENTS[i])).append(": ").append(line.isEmpty()?"—":number(line.get(index))).append(" · ");}html.append("<br>").append(Ui.t("hear.cursor")).append(String.format(Locale.ROOT," %.2f / %.2f s",position/44100.,bundle.frames()/44100.)).append(" · ").append(unit.getSelectedItem()).append("</html>");values.setText(html.toString());canvas.repaint();
    }
    private final class Canvas extends JPanel {
        Canvas(){setPreferredSize(new Dimension(640,400));setMinimumSize(new Dimension(350,200));}
        @Override protected void paintComponent(Graphics raw){super.paintComponent(raw);Graphics2D g=(Graphics2D)raw.create();g.setRenderingHint(RenderingHints.KEY_ANTIALIASING,RenderingHints.VALUE_ANTIALIAS_ON);int left=55,right=getWidth()-20,top=30,bottom=getHeight()-40;g.setColor(Ui.chartBackground());g.fillRect(left,top,Math.max(1,right-left),Math.max(1,bottom-top));
            if(bundle==null){g.setColor(Ui.foreground());g.drawString(Ui.t("hear.no.data"),left+10,top+35);g.dispose();return;}
            double low=unit.getSelectedIndex()==2?-85:15,high=unit.getSelectedIndex()==2?0:95;
            for(String component:COMPONENTS)for(Object point:curve(component))if(point instanceof Number n){low=Math.min(low,Math.floor(n.doubleValue()/10)*10);high=Math.max(high,Math.ceil(n.doubleValue()/10)*10);}
            low=Math.max(low,unit.getSelectedIndex()==2?-140:-20);high=Math.max(high,low+20);double min=low,max=high,duration=bundle.frames()/44100.;
            List<?> gains=(List<?>)bundle.timeline().get("gain_mean");if(mode==4){g.setColor(new Color(220,150,60,30));for(int i=0;i<gains.size();i++)if(((Number)gains.get(i)).doubleValue()<.999){int x=left+(int)((right-left)*i*.25/duration),end=left+(int)((right-left)*(i+1)*.25/duration);g.fillRect(x,top,Math.max(1,end-x),bottom-top);}}
            for(int i=0;i<=5;i++){int y=top+(bottom-top)*i/5;g.setColor(new Color(110,125,140,90));g.drawLine(left,y,right,y);g.setColor(Ui.foreground());g.drawString(String.format(Locale.ROOT,"%.0f",max-(max-min)*i/5),8,y+4);int x=left+(right-left)*i/5;g.drawString(String.format(Locale.ROOT,"%.1fs",duration*i/5),Math.max(left,x-16),bottom+22);}
            for(int c=0;c<5;c++)if(visible[c].isSelected()){List<?> points=curve(COMPONENTS[c]);g.setColor(COLORS[c]);g.setStroke(new BasicStroke(c==4?2.3f:1.3f));int px=0,py=0;boolean prior=false;for(int i=0;i<points.size();i++){Object point=points.get(i);if(!(point instanceof Number n)){prior=false;continue;}int x=left+(int)((right-left)*((Number)((List<?>)bundle.timeline().get("time_seconds")).get(i)).doubleValue()/duration),y=top+(int)((max-Math.max(min,n.doubleValue()))/(max-min)*(bottom-top));if(prior)g.drawLine(px,py,x,y);prior=true;px=x;py=y;}}
            if(mode==4){g.setColor(new Color(223,113,113));for(Object cue:(List<?>)bundle.timeline().get("cue_frames")){int x=left+(int)((right-left)*((Number)cue).doubleValue()/bundle.frames());g.drawLine(x,top,x,bottom);g.fillPolygon(new int[]{x-4,x+4,x},new int[]{top,top,top+7},3);}}
            int cursor=left+(int)((right-left)*position/bundle.frames());g.setColor(Ui.foreground());g.setStroke(new BasicStroke(1));g.drawLine(cursor,top,cursor,bottom);g.drawString(unit.getSelectedItem().toString(),left,18);g.dispose();
        }
    }
}
