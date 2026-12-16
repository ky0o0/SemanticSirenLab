package lab;
import java.awt.*;import java.awt.event.*;import java.awt.image.BufferedImage;import javax.imageio.ImageIO;import java.io.File;import java.nio.file.Path;import javax.swing.*;
public class LiveChartZoomTest{
  static void check(boolean ok,String why){if(!ok)throw new AssertionError(why);System.out.println("ok  "+why);}
  public static void main(String[] a)throws Exception{
    System.setProperty("lab.testMode","true");Ui.initialize(Path.of(a[0]));Toolkit.getDefaultToolkit();Class.forName("java.awt.event.MouseEvent");Class.forName("java.awt.event.MouseWheelEvent");
    SwingUtilities.invokeAndWait(()->{try{
      LiveMonitorView v=new LiveMonitorView();v.begin(1);long frames=0;java.util.Random r=new java.util.Random(3);
      for(int i=0;i<5*60*50;i++){long end=frames+882;double t=i/50.0;boolean siren=(t>60&&t<75)||(t>200&&t<210);double base=-55+r.nextGaussian()*3+(siren?25:0);v.level(new InputLevel.Sample(frames,end,base,base+8,false),1);frames=end;if(i%24==0)v.add(siren?.8:.01,.01,frames,siren,false);}
      v.thresholds(.2,.2);JFrame f=new JFrame();f.add(v);f.setSize(1200,820);f.setVisible(true);f.validate();
      long end=frames;LiveMonitorView.Snapshot s=v.snapshot();
      check(s.right()==end&&s.right()-s.left()==LiveMonitorView.SPAN,"default view follows newest 30 s");
      Component plot=((JSplitPane)v.getComponent(1)).getTopComponent();int w=plot.getWidth(),h=plot.getHeight();
      // wheel up (zoom in) at the middle
      plot.dispatchEvent(new MouseWheelEvent(plot,MouseEvent.MOUSE_WHEEL,System.currentTimeMillis(),0,(58+w-18)/2,h/2,0,false,MouseWheelEvent.WHEEL_UNIT_SCROLL,1,-3));
      LiveMonitorView.Snapshot z=v.snapshot();long zs=z.right()-z.left();
      check(zs<LiveMonitorView.SPAN&&zs>=LiveMonitorView.MIN_SPAN,"wheel up zooms in ("+String.format("%.1f",zs/44100.)+" s)");
      check(z.right()<end,"zooming at the middle leaves live follow");
      // drag right by 300 px = look back in time
      long before=z.left();
      plot.dispatchEvent(new MouseEvent(plot,MouseEvent.MOUSE_PRESSED,0,InputEvent.BUTTON1_DOWN_MASK,600,200,1,false,MouseEvent.BUTTON1));
      plot.dispatchEvent(new MouseEvent(plot,MouseEvent.MOUSE_DRAGGED,0,InputEvent.BUTTON1_DOWN_MASK,900,200,1,false,MouseEvent.BUTTON1));
      plot.dispatchEvent(new MouseEvent(plot,MouseEvent.MOUSE_RELEASED,0,0,900,200,1,false,MouseEvent.BUTTON1));
      LiveMonitorView.Snapshot p=v.snapshot();
      check(p.left()<before&&p.right()-p.left()==zs,"drag right pans back, zoom level kept");
      // new input arrives: manual view must stay put
      for(int i=0;i<500;i++){long e2=frames+882;v.level(new InputLevel.Sample(frames,e2,-50,-42,false),1);frames=e2;}v.thresholds(.2,.2);
      check(v.snapshot().left()==p.left(),"view stays put while new input arrives");
      // drag far left past the newest -> resumes follow
      plot.dispatchEvent(new MouseEvent(plot,MouseEvent.MOUSE_PRESSED,0,InputEvent.BUTTON1_DOWN_MASK,900,200,1,false,MouseEvent.BUTTON1));
      plot.dispatchEvent(new MouseEvent(plot,MouseEvent.MOUSE_DRAGGED,0,InputEvent.BUTTON1_DOWN_MASK,-200000,200,1,false,MouseEvent.BUTTON1));
      long e3=frames+882;v.level(new InputLevel.Sample(frames,e3,-50,-42,false),1);frames=e3;v.thresholds(.2,.2);
      check(v.snapshot().right()==frames,"dragging to the newest edge follows live input again");
      // zoom fully out -> capped at history length
      for(int i=0;i<40;i++)plot.dispatchEvent(new MouseWheelEvent(plot,MouseEvent.MOUSE_WHEEL,0,0,w/2,h/2,0,false,MouseWheelEvent.WHEEL_UNIT_SCROLL,1,3));
      LiveMonitorView.Snapshot o=v.snapshot();check(o.left()>=0&&o.right()-o.left()<=frames,"zoom out stops at the whole history");
      check(o.levels().size()<=LiveMonitorView.WHOLE_BUCKETS+1,"crowded view is thinned ("+o.levels().size()+" points)");
      // zoom in on the first siren to save a picture
      v.setView((long)(55*44100),(long)(80*44100));LiveMonitorView.Snapshot q=v.snapshot();
      check(q.levels().size()<1500&&q.levels().get(1).endFrame()-q.levels().get(1).startFrame()==882,"zoomed view shows raw 20 ms detail ("+q.levels().size()+" points)");
      check(q.cursor()<0||(q.cursor()>=q.left()&&q.cursor()<=q.right()),"cursor stays inside the visible window");BufferedImage img=new BufferedImage(1200,820,BufferedImage.TYPE_INT_RGB);var g=img.createGraphics();v.paint(g);g.dispose();ImageIO.write(img,"png",new File(a[1]));
      f.dispose();
    }catch(Exception e){throw new RuntimeException(e);}});
    System.out.println("PASS zoom/pan");System.exit(0);
  }
}
