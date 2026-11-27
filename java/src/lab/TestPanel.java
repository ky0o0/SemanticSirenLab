package lab;
import javax.swing.*;
import java.awt.*;
import java.nio.file.*;
import java.time.*;
import java.util.*;

final class TestPanel extends JPanel implements AutoCloseable {
    private final Path root;private final Main app;private final ProcessTask task=new ProcessTask();private final SafePlayer player=new SafePlayer();
    private final JButton load=new JButton("导入音频…"),run=new JButton("运行官方 AI"),raw=new JButton("试听原音"),extracted=new JButton("试听AI结果"),stop=new JButton("停止试听"),cancel=new JButton("取消任务"),save=new JButton("保存AI音频…"),csv=new JButton("导出逐块CSV…"),bench=new JButton("60秒性能测试"),latency=new JButton("端到端录音分析…");
    private final JComboBox<AudioEngine.Device> outputs=new JComboBox<>();private final JSlider volume=new JSlider(0,25,10);
    private final JComboBox<Integer> blocks=new JComboBox<>(new Integer[]{832,416,1664});private final JSpinner threads=new JSpinner(new SpinnerNumberModel(2,1,12,1));
    private final JButton refreshOutputs=new JButton("刷新输出设备");
    private final JLabel fileLabel=new JLabel("尚未导入音频"),state=new JLabel("输出关闭 · 不自动试听"),stats=new JLabel("尚无AI结果");
    private final PlotPanel waveform=new PlotPanel("波形对比（左声道包络）",false),spectrum=new PlotPanel("频谱对比（实际样本，前30秒）",true);
    private final JTextArea log=new JTextArea(5,60);private Path selected,input,output,directory;
    TestPanel(Path root,Main app){
        super(new BorderLayout(12,12));this.root=root;this.app=app;setBorder(BorderFactory.createEmptyBorder(16,16,16,16));
        JPanel controls=new JPanel();controls.setLayout(new BoxLayout(controls,BoxLayout.Y_AXIS));controls.add(Main.row(load,run,bench,cancel,new JLabel("线程"),threads,new JLabel("帧/块"),blocks,refreshOutputs));
        outputs.setPreferredSize(new Dimension(270,30));volume.setPreferredSize(new Dimension(140,30));controls.add(Main.row(raw,extracted,stop,new JLabel("输出"),outputs,new JLabel("试听音量%"),volume));controls.add(Main.row(save,csv,latency));controls.add(Main.row(fileLabel));controls.add(Main.row(state));controls.add(Main.row(stats));add(controls,BorderLayout.NORTH);
        JPanel plots=new JPanel(new GridLayout(2,1,0,12));plots.add(waveform);plots.add(spectrum);add(plots,BorderLayout.CENTER);
        log.setEditable(false);log.setLineWrap(true);log.setFont(new Font(Font.MONOSPACED,Font.PLAIN,11));add(new JScrollPane(log),BorderLayout.SOUTH);
        for(var d:AudioEngine.devices(false))outputs.addItem(d);setReady(false);
        load.addActionListener(e->{JFileChooser picker=new JFileChooser(root.resolve("samples").toFile());picker.setFileFilter(new javax.swing.filechooser.FileNameExtensionFilter("音频 WAV / MP3 / FLAC / OGG","wav","mp3","flac","ogg"));if(picker.showOpenDialog(this)==JFileChooser.APPROVE_OPTION)importAudio(picker.getSelectedFile().toPath());});
        run.addActionListener(e->runAi());raw.addActionListener(e->play(input));extracted.addActionListener(e->play(output));stop.addActionListener(e->mute());cancel.addActionListener(e->{task.cancel();state.setText("正在取消；输出关闭");mute();});
        save.addActionListener(e->copyFile(output,"AI提取.wav"));csv.addActionListener(e->copyFile(directory.resolve("blocks.csv"),"blocks.csv"));bench.addActionListener(e->benchmark());latency.addActionListener(e->latency());
        volume.addChangeListener(e->player.setGain(volume.getValue()/100.0));
        refreshOutputs.addActionListener(e->{mute();outputs.removeAllItems();for(var device:AudioEngine.devices(false))outputs.addItem(device);state.setText("输出设备已刷新；试听仍关闭");});
    }
    boolean busy(){return task.busy();}
    void mute(){player.stop();state.setText("试听输出已关闭");}
    private void setReady(boolean busy){load.setEnabled(!busy);run.setEnabled(!busy&&selected!=null);bench.setEnabled(!busy&&input!=null);raw.setEnabled(!busy&&input!=null);extracted.setEnabled(!busy&&output!=null);save.setEnabled(!busy&&output!=null);csv.setEnabled(!busy&&directory!=null&&Files.exists(directory.resolve("blocks.csv")));cancel.setEnabled(busy);latency.setEnabled(!busy);threads.setEnabled(!busy);blocks.setEnabled(!busy);refreshOutputs.setEnabled(!busy);}
    private java.util.List<String> python(String file,String... args){var command=new ArrayList<String>();command.add(root.resolve(".venv/Scripts/python.exe").toString());command.add("-X");command.add("utf8");command.add("-u");command.add(root.resolve("backend/"+file).toString());command.addAll(Arrays.asList(args));return command;}
    private boolean permitted(){if(app.liveRunning()){state.setText("请先Stop Live；避免资源争用");return false;}return !task.busy();}
    void importAudio(Path file){
        if(!permitted())return;mute();selected=file;input=null;output=null;directory=root.resolve("experiments/previews").resolve(Instant.now().toString().replace(':','-'));fileLabel.setText(file.toString());
        waveform.setData(null,null);spectrum.setData(null,null);stats.setText("正在读取所选文件；尚无本次结果");
        execute(python("audio_tool.py",file.toString(),directory.toString()),()->{input=directory.resolve("input.wav");loadAnalysis(directory);stats.setText("已按模型要求转为44.1kHz；原声道/采样率保留在元数据中");});
    }
    private void runAi(){
        if(selected==null||!permitted())return;mute();Path runDir=root.resolve("experiments/tests").resolve(Instant.now().toString().replace(':','-'));
        output=null;directory=runDir;waveform.setData(null,null);spectrum.setData(null,null);stats.setText("正在运行本次官方AI；结果尚未生成");
        execute(python("experiment.py",selected.toString(),"--threads",threads.getValue().toString(),"--block",blocks.getSelectedItem().toString(),"--output",runDir.toString()),()->{directory=runDir;input=runDir.resolve("input.wav");output=runDir.resolve("output.wav");loadAnalysis(runDir);showStats(runDir);app.refreshResults();});
    }
    private void execute(java.util.List<String> command,Runnable success){
        mute();setReady(true);state.setText("后台任务运行中 · 输出关闭");log.setText("");
        task.run(command,root,text->{if(log.getDocument().getLength()<30000)log.append(text+"\n");},(exit,text)->{
            if(exit==0){try{state.setText("处理完成 · 输出仍关闭；试听需点击按钮");success.run();}catch(Exception e){state.setText("读取结果失败："+e.getMessage());}}
            else state.setText(exit==-2?"任务已取消 · 输出关闭":"任务失败（退出码"+exit+"）；详情见日志");setReady(false);
        });
    }
    @SuppressWarnings("unchecked") private void loadAnalysis(Path folder){
        try{Map<String,Object> data=(Map<String,Object>)Json.parse(Files.readString(folder.resolve("analysis.json")));waveform.setData((java.util.List<?>)data.get("input_envelope"),(java.util.List<?>)data.get("output_envelope"));spectrum.setData((java.util.List<?>)data.get("input_spectrum"),(java.util.List<?>)data.get("output_spectrum"));}catch(Exception e){throw new IllegalStateException(e);}
    }
    @SuppressWarnings("unchecked") private void showStats(Path folder){
        try{Map<String,Object> s=(Map<String,Object>)Json.parse(Files.readString(folder.resolve("summary.json")));stats.setText(String.format(Locale.ROOT,"平均 %.2f ms   P50 %.2f   P95 %.2f   P99 %.2f   最大 %.2f   RTF %.3f   超预算 %s",s.get("mean_ms"),s.get("p50_ms"),s.get("p95_ms"),s.get("p99_ms"),s.get("max_ms"),s.get("rtf"),s.get("deadline_misses")));}catch(Exception e){stats.setText("统计读取失败："+e.getMessage());}
    }
    private void play(Path file){if(file==null)return;if(app.liveRunning()){state.setText("请先停止Live，再试听，避免声学反馈");return;}player.play(file,(AudioEngine.Device)outputs.getSelectedItem(),volume.getValue()/100.0,text->SwingUtilities.invokeLater(()->state.setText(text)));}
    private void copyFile(Path from,String name){
        if(from==null||!Files.isRegularFile(from)){state.setText("没有可导出的结果");return;}JFileChooser choose=new JFileChooser();choose.setSelectedFile(new java.io.File(name));if(choose.showSaveDialog(this)!=JFileChooser.APPROVE_OPTION)return;Path to=choose.getSelectedFile().toPath();
        if(Files.exists(to)&&JOptionPane.showConfirmDialog(this,"覆盖目标文件？","保存",JOptionPane.YES_NO_OPTION)!=JOptionPane.YES_OPTION)return;
        new SwingWorker<Void,Void>(){protected Void doInBackground()throws Exception{Files.copy(from,to,StandardCopyOption.REPLACE_EXISTING);return null;}protected void done(){try{get();state.setText("已保存："+to);}catch(Exception e){state.setText("保存失败："+e.getMessage());}}}.execute();
    }
    private void benchmark(){
        if(!permitted()||input==null)return;Path out=root.resolve("experiments/performance").resolve(Instant.now().toString().replace(':','-'));
        java.util.List<String> command=new ArrayList<>(java.util.List.of(Path.of(System.getProperty("java.home"),"bin/java.exe").toString(),"-Xmx256m","-Dlab.root="+root,"-cp",System.getProperty("java.class.path"),"lab.Main","--benchmark","60",threads.getValue().toString(),blocks.getSelectedItem().toString(),out.toString(),input.toString()));
        execute(command,()->{showStats(out);app.refreshResults();});
    }
    private void latency(){
        if(!permitted())return;JFileChooser picker=new JFileChooser();picker.setDialogTitle("双通道同步声学录音：左参考，右耳机实际声学输出");if(picker.showOpenDialog(this)!=JFileChooser.APPROVE_OPTION)return;
        execute(python("latency.py",picker.getSelectedFile().getAbsolutePath()),()->state.setText("候选延迟见日志；不能自动视为已验证声学端到端"));
    }
    @Override public void close(){player.close();task.close();}
}
