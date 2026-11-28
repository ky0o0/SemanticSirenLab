package lab;
import javax.swing.*;
import java.awt.*;
import java.awt.event.*;
import java.nio.file.*;
/** 自有Swing组件的尺寸回归：不操作桌面、不打开音频设备。 */
final class LayoutTest {
    static void run(Path root)throws Exception{
        System.setProperty("lab.testMode","true");SwingUtilities.invokeAndWait(()->{
            Main app=new Main(root);
            try{
                app.addNotify();JTabbedPane tabs=findTabs(app.getContentPane());
                for(String language:new String[]{"zh","ja","en"})for(boolean dark:new boolean[]{false,true})for(int[] size:new int[][]{{1000,720},{1180,860},{1600,1000}}){
                    Ui.language=language;Ui.dark=dark;Ui.applyDefaults();Ui.apply(app.getContentPane());
                    app.setSize(size[0],size[1]);
                    for(int tab=0;tab<tabs.getTabCount();tab++){
                        tabs.setSelectedIndex(tab);app.validate();layout(app.getContentPane());layout(app.getContentPane());
                        check(app.getContentPane(),size[0]+"x"+size[1]+" / "+tabs.getTitleAt(tab));
                    }
                }
                SelfTest.check(Ui.missing.isEmpty(),"Missing localization keys: "+Ui.missing);
                System.out.println("Responsive layout: 4 pages x 3 languages x 2 themes x 3 sizes PASS");
            }finally{app.dispatchEvent(new WindowEvent(app,WindowEvent.WINDOW_CLOSING));}
        });
    }
    private static JTabbedPane findTabs(Container parent){for(Component c:parent.getComponents()){if(c instanceof JTabbedPane t)return t;if(c instanceof Container child){JTabbedPane t=findTabs(child);if(t!=null)return t;}}return null;}
    private static void layout(Container parent){parent.doLayout();for(Component c:parent.getComponents())if(c instanceof Container child&&c.isVisible())layout(child);}
    private static void check(Container parent,String context){
        for(Component c:parent.getComponents()){
            if(!c.isVisible())continue;
            if(c instanceof AbstractButton||c instanceof JComboBox<?>||c instanceof JSlider||c instanceof JSpinner){
                Rectangle b=c.getBounds();if(b.width>0&&b.height>0&&(b.x< -2||b.y< -2||b.x+b.width>parent.getWidth()+2||b.y+b.height>parent.getHeight()+2))
                    throw new AssertionError(context+": clipped "+c.getClass().getSimpleName()+" "+(c instanceof AbstractButton button?button.getText():"")+" "+b+" in "+parent.getSize());
            }
            if(c instanceof Container child)check(child,context);
        }
    }
}
