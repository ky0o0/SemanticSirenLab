package lab;
import javax.swing.*;
import java.awt.*;
import java.awt.event.*;
import java.nio.file.*;
/** Java17标准Swing桌面App：Live / Test / Results。所有重任务离开EDT。 */
public final class Main extends JFrame {
    private final LivePanel live;private final TestPanel test;private final ResultsPanel results;private final ExperimentPanel experiment;
    Main(Path root){
        super("Semantic Siren Lab");try{if(!Ui.ready())Ui.initialize(root);}catch(Exception e){throw new IllegalStateException("Restore config/locales.json: "+e.getMessage(),e);}setTitle(Ui.t("app.title"));setDefaultCloseOperation(WindowConstants.DO_NOTHING_ON_CLOSE);
        JPanel content=new JPanel(new BorderLayout(0,8));content.setBorder(BorderFactory.createEmptyBorder(12,12,12,12));setContentPane(content);
        JLabel title=new JLabel("Semantic Siren Lab");title.setFont(title.getFont().deriveFont(Font.BOLD,24));
        JButton panic=new JButton(Ui.t("panic"));panic.putClientProperty("ui.danger",true);panic.setForeground(new Color(180,38,48));
        JPanel heading=new JPanel(new BorderLayout());heading.add(row(title,new JLabel(Ui.t("engine.label"))),BorderLayout.WEST);heading.add(panic,BorderLayout.EAST);
        JPanel top=new JPanel();top.setLayout(new BoxLayout(top,BoxLayout.Y_AXIS));top.add(heading);JComboBox<String> language=new JComboBox<>(new String[]{"中文","日本語","English"});language.setSelectedIndex(Ui.language.equals("ja")?1:Ui.language.equals("en")?2:0);JCheckBox dark=new JCheckBox(Ui.t("theme.dark"),Ui.dark);JButton guide=new JButton(Ui.t("tutorial"));top.add(row(new JLabel(Ui.t("language")),language,dark,guide));JTextArea safety=new JTextArea(Ui.t("app.safety"),2,60);safety.setLineWrap(true);safety.setWrapStyleWord(true);safety.setEditable(false);safety.setOpaque(false);top.add(safety);content.add(top,BorderLayout.NORTH);
        live=new LivePanel(root,this);test=new TestPanel(root,this);results=new ResultsPanel(root);experiment=new ExperimentPanel(root,this);JTabbedPane tabs=new JTabbedPane();tabs.addTab("Live · 实时运行",live);tabs.addTab("Test · 音频实验",test);tabs.addTab("Results · 研究记录",results);tabs.addTab(Ui.t("tab.experiment"),experiment);content.add(tabs,BorderLayout.CENTER);
        tabs.addChangeListener(e->{if(tabs.getSelectedIndex()==2)results.refresh();});panic.addActionListener(e->{live.mute();test.mute();});
        addWindowListener(new WindowAdapter(){@Override public void windowClosing(WindowEvent e){test.close();experiment.close();live.close();Ui.save();dispose();}});
        language.addActionListener(e->{Ui.language=new String[]{"zh","ja","en"}[language.getSelectedIndex()];Ui.applyDefaults();setTitle(Ui.t("app.title"));safety.setText(Ui.t("app.safety"));Ui.apply(content);content.revalidate();Ui.save();});dark.addActionListener(e->{Ui.dark=dark.isSelected();Ui.applyDefaults();Ui.apply(content);Ui.save();});guide.addActionListener(e->JOptionPane.showMessageDialog(this,Ui.t("tutorial.text"),Ui.t("tutorial"),JOptionPane.INFORMATION_MESSAGE));
        setMinimumSize(new Dimension(1000,720));Dimension screen=Toolkit.getDefaultToolkit().getScreenSize();setSize(Math.min(1280,screen.width-30),Math.min(940,screen.height-50));setLocationRelativeTo(null);Ui.apply(content);results.refresh();if(!Ui.settingsWarning.isEmpty())safety.append("\n"+Ui.settingsWarning);if(!Boolean.getBoolean("lab.testMode")&&!Boolean.TRUE.equals(Ui.settings.get("tutorial_seen")))SwingUtilities.invokeLater(()->{if(isDisplayable()&&isVisible()){JOptionPane.showMessageDialog(this,Ui.t("tutorial.text"),Ui.t("tutorial"),JOptionPane.INFORMATION_MESSAGE);Ui.settings.put("tutorial_seen",true);Ui.save();}});
    }
    static JPanel row(Component... children){JPanel p=new WrapPanel();for(Component child:children)p.add(child);return p;}
    boolean taskBusy(){return test.busy()||experiment.busy();}boolean testBusy(){return test.busy();}boolean experimentBusy(){return experiment.busy();}void prepareExperiment(){test.mute();live.mute();}boolean liveRunning(){return live.running();}void refreshResults(){results.refresh();}
    void prepareLive(){test.mute();}
    public static void main(String[] args)throws Exception{
        Path root=Path.of(System.getProperty("lab.root",".")).toAbsolutePath().normalize();
        if(args.length>0&&args[0].equals("--pipeline-benchmark")){PipelineBenchmark.run(root,Path.of(args[1]));return;}
        if(args.length>0&&args[0].equals("--benchmark")){Benchmark.run(root,Double.parseDouble(args[1]),Integer.parseInt(args[2]),Integer.parseInt(args[3]),Path.of(args[4]),args.length>5?Path.of(args[5]):null);return;}
        if(args.length>0&&args[0].equals("--devices")){System.out.println("Java "+System.getProperty("java.version"));System.out.println("Inputs: "+AudioEngine.devices(true));System.out.println("Outputs: "+AudioEngine.devices(false));return;}
        if(args.length>0&&args[0].equals("--diagnostics")){Diagnostics.run(root);return;}
        if(args.length>0&&args[0].equals("--detection-test")){DetectionSelfTest.run(root,args.length>1?Path.of(args[1]):null);return;}
        if(args.length==3&&args[0].equals("--detection-stability")){DetectionStability.run(root,Path.of(args[1]),Integer.parseInt(args[2]));return;}
        if(args.length==3&&args[0].equals("--detection-pipeline-stability")){DetectionPipelineStability.run(root,Path.of(args[1]),Integer.parseInt(args[2]));return;}
        if(args.length>0&&args[0].equals("--self-test")){SelfTest.run(root);return;}
        if(args.length==5&&args[0].equals("--file-parity")){FileParity.run(root,Path.of(args[1]),Path.of(args[2]),Integer.parseInt(args[3]),args[4]);return;}
        if(args.length>0&&args[0].equals("--lifecycle-test")){LifecycleTest.run(root);return;}
        if(args.length>0&&args[0].equals("--module-test")){ModuleTest.run(root);return;}
        if(args.length>0&&args[0].equals("--ui-file-flow-test")){UiFlowTest.run(root);return;}
        if(args.length>0&&args[0].equals("--ui-lifecycle-test")){
            System.setProperty("lab.testMode","true");SwingUtilities.invokeLater(()->{Main app=new Main(root);app.setVisible(true);javax.swing.Timer timer=new javax.swing.Timer(1200,e->app.dispatchEvent(new WindowEvent(app,WindowEvent.WINDOW_CLOSING)));timer.setRepeats(false);timer.start();});return;
        }
        if(args.length>0&&args[0].equals("--file-test")){SelfTest.fileTest(root,Path.of(args[1]));return;}
        UIManager.setLookAndFeel(UIManager.getSystemLookAndFeelClassName());Font font=new Font("Microsoft YaHei UI",Font.PLAIN,12);for(Object key:UIManager.getDefaults().keySet().toArray())if(key.toString().endsWith(".font"))UIManager.put(key,font);
        if(args.length==0||args[0].equals("--detect")){Ui.initialize(root);SwingUtilities.invokeLater(()->{try{new DetectionWindow(root).setVisible(true);}catch(Exception e){e.printStackTrace();JOptionPane.showMessageDialog(null,Ui.publicText(e.toString()));}});return;}
        if(args.length>0&&args[0].equals("--layout-test")){LayoutTest.run(root);return;}
        SwingUtilities.invokeLater(()->{Main app=new Main(root);app.setVisible(true);if(args.length>1&&args[0].equals("--open-test")){((JTabbedPane)((JPanel)app.getContentPane()).getComponent(1)).setSelectedIndex(1);app.test.importAudio(Path.of(args[1]));}});
    }
}
