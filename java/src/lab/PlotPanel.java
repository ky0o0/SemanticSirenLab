package lab;
import javax.swing.*;
import java.awt.*;
import java.util.*;
/** 绘制真实包络/频谱；数据缺失时显示提示，不绘制示例曲线。 */
final class PlotPanel extends JPanel {
    private final String title;private final boolean spectrum;
    private java.util.List<?> first,second;private String firstName="原始",secondName="AI输出";private double seconds,rangeStart=-1,rangeEnd=-1;private java.util.function.BiConsumer<Double,Double> selection;private int anchor;
    PlotPanel(String title,boolean spectrum){this.title=title;this.spectrum=spectrum;setPreferredSize(new Dimension(500,200));setMinimumSize(new Dimension(280,140));addMouseListener(new java.awt.event.MouseAdapter(){public void mousePressed(java.awt.event.MouseEvent e){anchor=e.getX();}public void mouseReleased(java.awt.event.MouseEvent e){if(selection==null||spectrum||seconds<=0||first==null)return;double a=Math.max(0,Math.min(1,(Math.min(anchor,e.getX())-45.0)/Math.max(1,getWidth()-63)))*seconds,b=Math.max(0,Math.min(1,(Math.max(anchor,e.getX())-45.0)/Math.max(1,getWidth()-63)))*seconds;if(b-a>.01){rangeStart=a;rangeEnd=b;selection.accept(a,b);repaint();}}});}
    void setData(java.util.List<?> a,java.util.List<?> b){first=a;second=b;repaint();}
    void setNames(String a,String b){firstName=a;secondName=b;}
    void timeline(double value){seconds=value;rangeStart=rangeEnd=-1;repaint();}
    void selection(java.util.function.BiConsumer<Double,Double> callback){selection=callback;}
    @Override protected void paintComponent(Graphics graphics){
        super.paintComponent(graphics);Graphics2D g=(Graphics2D)graphics.create();g.setRenderingHint(RenderingHints.KEY_ANTIALIASING,RenderingHints.VALUE_ANTIALIAS_ON);
        int w=getWidth(),h=getHeight(),left=45,right=w-18,top=42,bottom=h-28;
        g.setColor(Ui.chartBackground());g.fillRoundRect(0,0,w,h,14,14);g.setColor(Ui.foreground());g.drawString(Ui.literal(title),14,23);
        g.setColor(new Color(67,82,103));for(int i=0;i<=4;i++){int y=top+(bottom-top)*i/4;g.drawLine(left,y,right,y);g.drawString(spectrum?Integer.toString(-i*40):String.format(Locale.ROOT,"%.1f",1-i*.5),5,y+4);}
        g.setColor(Ui.foreground());g.drawString(spectrum?"0 → 22050 Hz   Welch PSD (dB/Hz)":seconds>0?String.format(Locale.ROOT,"0 → %.3f s (left; ±1)",seconds):"Time → (left; ±1)",left,h-8);
        if(first==null||first.isEmpty()){g.drawString(Ui.t("no.data"),left+15,top+35);g.dispose();return;}
        draw(g,first,new Color(83,176,247),left,right,top,bottom);if(second!=null)draw(g,second,new Color(59,218,173),left,right,top,bottom);
        if(rangeStart>=0){g.setColor(new Color(60,140,230,45));g.fillRect(left+(int)((right-left)*rangeStart/seconds),top,(int)((right-left)*(rangeEnd-rangeStart)/seconds),bottom-top);}
        g.setColor(new Color(83,176,247));g.drawString(Ui.literal(firstName),w-210,23);if(second!=null){g.setColor(new Color(59,218,173));g.drawString(Ui.literal(secondName),w-115,23);}g.dispose();
    }
    private void draw(Graphics2D g,java.util.List<?> values,Color color,int l,int r,int t,int b){
        g.setColor(color);int previousX=0,previousY=0;
        for(int i=0;i<values.size();i++){
            Object item=values.get(i);if(!(item instanceof java.util.List<?> pair)||pair.size()<2)continue;
            double a=((Number)pair.get(0)).doubleValue(),v=((Number)pair.get(1)).doubleValue();
            int x=spectrum?l+(int)((r-l)*a/22050):l+(r-l)*i/Math.max(1,values.size()-1);
            if(spectrum){int y=t+(int)((b-t)*Math.max(0,Math.min(1,-v/160)));if(i>0)g.drawLine(previousX,previousY,x,y);previousX=x;previousY=y;}
            else{int y1=t+(int)((b-t)*(1-Math.max(-1,Math.min(1,a)))/2),y2=t+(int)((b-t)*(1-Math.max(-1,Math.min(1,v)))/2);g.drawLine(x,y1,x,y2);}
        }
    }
}
