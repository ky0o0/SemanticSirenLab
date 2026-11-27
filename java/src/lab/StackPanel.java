package lab;
import java.awt.*;
import javax.swing.*;
/** Scrollable single-column controls with full-width rows and measured wrap heights. */
final class StackPanel extends JPanel implements Scrollable {
    StackPanel(){setLayout(new LayoutManager(){public void addLayoutComponent(String n,Component c){}public void removeLayoutComponent(Component c){}public Dimension minimumLayoutSize(Container p){return new Dimension(280,50);}public Dimension preferredLayoutSize(Container p){return measure(false);}public void layoutContainer(Container p){measure(true);}});}
    private Dimension measure(boolean layout){int width=getWidth()>0?getWidth():320,y=5;for(Component c:getComponents())if(c.isVisible()){c.setSize(Math.max(10,width-16),c.getHeight());Dimension d=c.getPreferredSize();if(layout)c.setBounds(8,y,Math.max(10,width-16),d.height);y+=d.height+7;}return new Dimension(320,y+5);}
    public Dimension getPreferredScrollableViewportSize(){return new Dimension(320,500);}public int getScrollableUnitIncrement(Rectangle r,int o,int d){return 24;}public int getScrollableBlockIncrement(Rectangle r,int o,int d){return 150;}public boolean getScrollableTracksViewportWidth(){return true;}public boolean getScrollableTracksViewportHeight(){return false;}
}
