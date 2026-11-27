package lab;
import javax.swing.*;
import java.awt.*;
import java.awt.event.*;
import java.nio.file.*;
/** Java17标准Swing桌面App：Live / Test / Results。所有重任务离开EDT。 */
public final class Main extends JFrame {
    private final LivePanel live;private final TestPanel test;private final ResultsPanel results;
    Main(Path root){
        super("Semantic Siren Lab · 室内研究");setDefaultCloseOperation(WindowConstants.DO_NOTHING_ON_CLOSE);
        JPanel content=new JPanel(new BorderLayout(0,8));content.setBorder(BorderFactory.createEmptyBorder(12,12,12,12));setContentPane(content);
        JLabel title=new JLabel("Semantic Siren Lab");title.setFont(title.getFont().deriveFont(Font.BOLD,24));
        JButton panic=new JButton("立即停止所有音频输出");panic.setForeground(new Color(180,38,48));
        JPanel heading=new JPanel(new BorderLayout());heading.add(row(title,new JLabel("官方39.pt  ·  本地CPU  ·  Java17")),BorderLayout.WEST);heading.add(panic,BorderLayout.EAST);
        JPanel top=new JPanel(new BorderLayout());top.add(heading,BorderLayout.NORTH);top.add(new JLabel("  仅限室内受控研究。原型不提供道路安全保障；耳机 ANC 独立运行。"),BorderLayout.SOUTH);content.add(top,BorderLayout.NORTH);
        live=new LivePanel(root,this);test=new TestPanel(root,this);results=new ResultsPanel(root);JTabbedPane tabs=new JTabbedPane();tabs.addTab("Live · 实时运行",live);tabs.addTab("Test · 音频实验",test);tabs.addTab("Results · 研究记录",results);content.add(tabs,BorderLayout.CENTER);
        tabs.addChangeListener(e->{if(tabs.getSelectedIndex()==2)results.refresh();});panic.addActionListener(e->{live.mute();test.mute();});
        addWindowListener(new WindowAdapter(){@Override public void windowClosing(WindowEvent e){test.close();live.close();dispose();}});
        setMinimumSize(new Dimension(1000,720));setSize(1180,860);setLocationRelativeTo(null);results.refresh();
    }
    static JPanel row(Component... children){JPanel p=new JPanel(new FlowLayout(FlowLayout.LEFT,10,7));for(Component child:children)p.add(child);p.setAlignmentX(Component.LEFT_ALIGNMENT);return p;}
    boolean taskBusy(){return test.busy();}boolean liveRunning(){return live.running();}void refreshResults(){results.refresh();}
    void prepareLive(){test.mute();}
    public static void main(String[] args)throws Exception{
        Path root=Path.of(System.getProperty("lab.root",".")).toAbsolutePath().normalize();
        if(args.length>0&&args[0].equals("--benchmark")){Benchmark.run(root,Double.parseDouble(args[1]),Integer.parseInt(args[2]),Integer.parseInt(args[3]),Path.of(args[4]),args.length>5?Path.of(args[5]):null);return;}
        if(args.length>0&&args[0].equals("--devices")){System.out.println("Java "+System.getProperty("java.version"));System.out.println("Inputs: "+AudioEngine.devices(true));System.out.println("Outputs: "+AudioEngine.devices(false));return;}
        if(args.length>0&&args[0].equals("--diagnostics")){Diagnostics.run(root);return;}
        if(args.length>0&&args[0].equals("--self-test")){SelfTest.run(root);return;}
        if(args.length>0&&args[0].equals("--lifecycle-test")){LifecycleTest.run(root);return;}
        if(args.length>0&&args[0].equals("--ui-lifecycle-test")){
            SwingUtilities.invokeLater(()->{Main app=new Main(root);app.setVisible(true);javax.swing.Timer timer=new javax.swing.Timer(1200,e->app.dispatchEvent(new WindowEvent(app,WindowEvent.WINDOW_CLOSING)));timer.setRepeats(false);timer.start();});return;
        }
        if(args.length>0&&args[0].equals("--file-test")){SelfTest.fileTest(root,Path.of(args[1]));return;}
        UIManager.setLookAndFeel(UIManager.getSystemLookAndFeelClassName());Font font=new Font("Microsoft YaHei UI",Font.PLAIN,12);for(Object key:UIManager.getDefaults().keySet().toArray())if(key.toString().endsWith(".font"))UIManager.put(key,font);
        if(args.length>0&&args[0].equals("--layout-test")){LayoutTest.run(root);return;}
        SwingUtilities.invokeLater(()->{Main app=new Main(root);app.setVisible(true);if(args.length>1&&args[0].equals("--open-test")){((JTabbedPane)((JPanel)app.getContentPane()).getComponent(1)).setSelectedIndex(1);app.test.importAudio(Path.of(args[1]));}});
    }
}
