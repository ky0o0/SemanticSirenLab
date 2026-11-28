package lab;
import java.awt.*;
import javax.swing.*;
/** Flow rows report their wrapped height, allowing narrow windows and long translations. */
final class WrapPanel extends JPanel {
    WrapPanel(){super(new FlowLayout(FlowLayout.LEFT,8,5));setAlignmentX(LEFT_ALIGNMENT);}
    @Override public Dimension getPreferredSize(){
        Insets in=getInsets();int width=getWidth();if(width<=0&&getParent()!=null)width=getParent().getWidth();if(width<=0)width=320;
        int available=Math.max(40,width-in.left-in.right-16),used=0,row=0,height=10,max=0;
        for(Component c:getComponents())if(c.isVisible()){Dimension d=c.getPreferredSize();if(used>0&&used+8+d.width>available){height+=row+10;max=Math.max(max,used);used=0;row=0;}used+=(used==0?0:8)+d.width;row=Math.max(row,d.height);}
        return new Dimension(Math.min(width,Math.max(max,used)+in.left+in.right+16),height+row+in.top+in.bottom);
    }
    @Override public Dimension getMaximumSize(){return new Dimension(Integer.MAX_VALUE,getPreferredSize().height);}
}
