package lab;
import javax.swing.*;
import java.awt.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.atomic.*;

final class LivePanel extends JPanel implements AudioEngine.Listener,AutoCloseable {
    private final Path root;private final Main app;
    private final JComboBox<AudioEngine.Device> inputs=new JComboBox<>(),outputs=new JComboBox<>();
    private final JButton start=new JButton("Start"),stop=new JButton("Stop"),refresh=new JButton("刷新设备"),fileButton=new JButton("录音文件模拟…"),mic=new JButton("麦克风模式");
    private final JCheckBox ai=new JCheckBox("AI ON · siren",true),audible=new JCheckBox("开启低音量输出",false);
    private final JSlider volume=new JSlider(0,25,10);private final JSpinner threads=new JSpinner(new SpinnerNumberModel(2,1,12,1));
    private final JComboBox<Integer> blocks=new JComboBox<>(new Integer[]{832,416,1664});
    private final JLabel source=new JLabel("实时麦克风；不保存录音"),status=new JLabel("未启动 · 输出关闭"),timing=new JLabel("尚无运行数据"),resources=new JLabel("声学端到端延迟：未测量"),level=new JLabel("输入 / 播放电平：—");
    private final PlotPanel inputPlot=new PlotPanel("输入波形",false),outputPlot=new PlotPanel("AI输出波形（增益前）",false);
    private final AtomicReference<Frame> latest=new AtomicReference<>();private AudioEngine engine;private Path file;
    private final javax.swing.Timer timer;
    private record Frame(float[] raw,float[] extracted,AudioEngine.Metrics metrics){}
    LivePanel(Path root,Main app){
        super(new BorderLayout(12,12));this.root=root;this.app=app;setBorder(BorderFactory.createEmptyBorder(16,16,16,16));
        JPanel controls=new JPanel();controls.setLayout(new BoxLayout(controls,BoxLayout.Y_AXIS));
        inputs.setPreferredSize(new Dimension(330,30));outputs.setPreferredSize(new Dimension(330,30));
        controls.add(Main.row(new JLabel("麦克风"),inputs,new JLabel("输出设备"),outputs,refresh));
        controls.add(Main.row(fileButton,mic,source));
        volume.setPreferredSize(new Dimension(170,35));volume.setMajorTickSpacing(5);volume.setPaintTicks(true);volume.setPaintLabels(true);
        controls.add(Main.row(start,stop,ai,audible,new JLabel("音量 %"),volume,new JLabel("线程"),threads,new JLabel("每块帧数"),blocks));
        controls.add(Main.row(status));add(controls,BorderLayout.NORTH);
        JPanel plots=new JPanel(new GridLayout(2,1,0,12));plots.add(inputPlot);plots.add(outputPlot);add(plots,BorderLayout.CENTER);
        JPanel footer=new JPanel(new GridLayout(0,1,0,6));footer.add(level);footer.add(timing);footer.add(resources);footer.add(new JLabel("AI OFF 只停止软件提取并静音；不会关闭 XM6 的 ANC。"));add(footer,BorderLayout.SOUTH);
        stop.setEnabled(false);audible.setEnabled(false);refreshDevices();
        refresh.addActionListener(e->refreshDevices());start.addActionListener(e->start());stop.addActionListener(e->stop());
        fileButton.addActionListener(e->{JFileChooser choose=new JFileChooser(root.resolve("samples").toFile());choose.setFileFilter(new javax.swing.filechooser.FileNameExtensionFilter("WAV","wav"));if(choose.showOpenDialog(this)==JFileChooser.APPROVE_OPTION){file=choose.getSelectedFile().toPath();source.setText("文件模拟："+file.getFileName());}});
        mic.addActionListener(e->{file=null;source.setText("实时麦克风；不保存录音");});
        ai.addActionListener(e->{if(engine!=null)engine.setAi(ai.isSelected());if(!ai.isSelected()){audible.setSelected(false);status.setText("AI OFF · 输出已关闭 · ANC不受影响");}});
        audible.addActionListener(e->{if(engine!=null)engine.setAudible(audible.isSelected());});volume.addChangeListener(e->{if(engine!=null)engine.setGain(volume.getValue()/100.0);});
        timer=new javax.swing.Timer(100,e->render());timer.start();
    }
    void refreshDevices(){
        inputs.removeAllItems();outputs.removeAllItems();for(var d:AudioEngine.devices(true))inputs.addItem(d);for(var d:AudioEngine.devices(false))outputs.addItem(d);
        status.setText(inputs.getItemCount()==0?"未发现可用麦克风 · 可用录音文件模拟":"设备列表已刷新 · 尚未打开任何设备");
    }
    boolean running(){return engine!=null&&engine.isRunning();}
    private void active(boolean value){start.setEnabled(!value);stop.setEnabled(value);inputs.setEnabled(!value);outputs.setEnabled(!value);refresh.setEnabled(!value);threads.setEnabled(!value);blocks.setEnabled(!value);fileButton.setEnabled(!value);mic.setEnabled(!value);audible.setEnabled(value&&outputs.getItemCount()>0);}
    private void start(){
        if(app.taskBusy()){status.setText("请先等待或取消Test任务");return;}
        app.prepareLive();
        ai.setSelected(true);audible.setSelected(false);active(true);latest.set(null);
        engine=new AudioEngine(root,this);engine.setGain(volume.getValue()/100.0);engine.start((AudioEngine.Device)inputs.getSelectedItem(),(AudioEngine.Device)outputs.getSelectedItem(),file,(Integer)threads.getValue(),(Integer)blocks.getSelectedItem());
    }
    void stop(){audible.setSelected(false);if(engine!=null)engine.close();}
    void mute(){audible.setSelected(false);if(engine!=null)engine.mute();status.setText("输出已立即关闭");}
    public void update(float[] raw,float[] extracted,AudioEngine.Metrics m){latest.set(new Frame(raw,extracted,m));}
    public void status(String value){SwingUtilities.invokeLater(()->status.setText(value));}
    public void finished(String value){SwingUtilities.invokeLater(()->{active(false);audible.setSelected(false);status.setText(value);app.refreshResults();});}
    private void render(){
        Frame frame=latest.getAndSet(null);if(frame==null)return;inputPlot.setData(envelope(frame.raw()),null);outputPlot.setData(envelope(frame.extracted()),null);var m=frame.metrics();
        level.setText(String.format(Locale.ROOT,"输入 %.1f dBFS   播放 %.1f dBFS   AI %s   超预算 %d   空播放缓冲事件 %d   限幅样本 %d",db(m.inputRms()),db(m.outputRms()),m.ai()?"ON":"OFF",m.deadlineMisses(),m.underruns(),m.limiterSamples()));
        timing.setText(String.format(Locale.ROOT,"模型 %.2f ms  |  IPC往返 %.2f ms  |  读取后→入队 %.2f ms  |  输入/输出队列 %.1f / %.1f ms",m.modelMs(),m.ipcMs(),m.afterReadMs(),m.inputQueueMs(),m.outputQueueMs()));
        resources.setText(m.ai()?String.format(Locale.ROOT,"Python CPU %.1f%%（单核=100%%）  RSS %.1f MiB  |  声学端到端：未测量",m.cpuBackend(),m.rssBackend()/1048576):"AI OFF：后端CPU/RSS暂停采样，模型仍驻留；声学端到端未测量");
    }
    private static double db(double v){return 20*Math.log10(Math.max(v,1e-6));}
    private static java.util.List<java.util.List<Double>> envelope(float[] data){
        var out=new ArrayList<java.util.List<Double>>();for(int i=0;i<data.length/2;i++)out.add(java.util.List.of((double)data[i*2],(double)data[i*2]));return out;
    }
    @Override public void close(){timer.stop();stop();}
}
