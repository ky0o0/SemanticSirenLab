package lab;
import javax.swing.*;
import java.awt.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.atomic.*;

final class LivePanel extends JPanel implements AudioEngine.Listener,AutoCloseable {
    private final Path root;private final Main app;
    final TargetControls targets=new TargetControls();
    private final JComboBox<AudioEngine.Device> inputs=new JComboBox<>(),outputs=new JComboBox<>();
    private final JButton start=new JButton("Start"),stop=new JButton("Stop"),refresh=new JButton(Ui.t("refresh.devices")),fileButton=new JButton(Ui.t("file.simulation")),mic=new JButton(Ui.t("mic.mode")),restart=new JButton(Ui.t("restart"));
    private final JCheckBox ai=new JCheckBox("AI ON",true),audible=new JCheckBox(Ui.t("output.enable"),false);
    private final JSlider volume=new JSlider(0,25,10);private final JSpinner threads=new JSpinner(new SpinnerNumberModel(2,1,12,1));private final JComboBox<Integer> blocks=new JComboBox<>(new Integer[]{832,416,1664});
    private final JLabel source=new JLabel(Ui.t("source.mic")),status=new JLabel(Ui.t("idle")),timing=new JLabel(Ui.t("no.data")),resources=new JLabel(Ui.t("e2e.unverified")),level=new JLabel(Ui.t("no.data")),bellState=new JLabel("Bicycle bell: OFF"),javaState=new JLabel();
    private final PlotPanel inputPlot=new PlotPanel(Ui.t("wave.input"),false),outputPlot=new PlotPanel(Ui.t("wave.output"),false),sirenPlot=new PlotPanel(Ui.t("wave.siren"),false),hornPlot=new PlotPanel(Ui.t("wave.horn"),false);
    private final SpectralPanel spectrum=new SpectralPanel();private final AtomicReference<Frame> latest=new AtomicReference<>();private AudioEngine engine;private Path file;
    private final javax.swing.Timer timer;private int activeFrames=832,activeThreads=2;private long javaTime,wallTime;private boolean restarting;
    private record Frame(float[] raw,float[] extracted,float[] siren,float[] horn,AudioEngine.Metrics metrics){}
    LivePanel(Path root,Main app){
        super(new BorderLayout(12,12));this.root=root;this.app=app;setBorder(BorderFactory.createEmptyBorder(12,12,12,12));
        JPanel side=new JPanel();side.setLayout(new BoxLayout(side,BoxLayout.Y_AXIS));side.setBorder(BorderFactory.createEmptyBorder(4,4,8,8));
        side.add(row(start,stop));side.add(ai);side.add(audible);side.add(new JLabel(Ui.t("volume")));side.add(volume);
        side.add(new JLabel(Ui.t("microphone")));side.add(inputs);side.add(new JLabel(Ui.t("output.device")));side.add(outputs);side.add(row(refresh,mic));side.add(fileButton);side.add(targets);
        side.add(row(new JLabel(Ui.t("threads")),threads,new JLabel(Ui.t("block.frames")),blocks));side.add(restart);
        for(JComboBox<?> combo:new JComboBox<?>[]{inputs,outputs})combo.setMaximumSize(new Dimension(315,29));
        JScrollPane sidebar=new JScrollPane(side);sidebar.setPreferredSize(new Dimension(340,500));sidebar.setHorizontalScrollBarPolicy(ScrollPaneConstants.HORIZONTAL_SCROLLBAR_NEVER);add(sidebar,BorderLayout.WEST);
        JPanel visual=new JPanel(new BorderLayout(8,8));JPanel plots=new JPanel(new GridLayout(2,2,10,10));plots.add(inputPlot);plots.add(outputPlot);plots.add(sirenPlot);plots.add(hornPlot);visual.add(plots,BorderLayout.CENTER);visual.add(spectrum,BorderLayout.SOUTH);add(visual,BorderLayout.CENTER);
        JPanel footer=new JPanel(new GridLayout(0,1,0,3));footer.add(source);footer.add(status);footer.add(level);footer.add(timing);footer.add(resources);footer.add(bellState);footer.add(javaState);footer.add(new JLabel(Ui.t("ai.off.note")));add(footer,BorderLayout.SOUTH);
        stop.setEnabled(false);audible.setEnabled(false);refreshDevices();loadSettings();
        refresh.addActionListener(e->refreshDevices());start.addActionListener(e->start());stop.addActionListener(e->stop());restart.addActionListener(e->restart());
        fileButton.addActionListener(e->{JFileChooser choose=new JFileChooser(root.resolve("samples").toFile());choose.setFileFilter(new javax.swing.filechooser.FileNameExtensionFilter("PCM WAV","wav"));if(choose.showOpenDialog(this)==JFileChooser.APPROVE_OPTION)selectFile(choose.getSelectedFile().toPath());});
        mic.addActionListener(e->{file=null;source.setText(Ui.t("source.mic"));});
        ai.addActionListener(e->{if(engine!=null)engine.setAi(ai.isSelected());if(!ai.isSelected())mute();updateOutputControl();});audible.addActionListener(e->{if(engine!=null)engine.setAudible(audible.isSelected());});volume.addChangeListener(e->{if(engine!=null)engine.setGain(volume.getValue()/100.0);});
        targets.changed(()->{mute();latest.set(null);if(engine!=null)engine.setTargetSounds(targets.extraction(),targets.bell.isSelected(),targets.independent());updateOutputControl();});
        targets.profile.addActionListener(e->{blocks.setSelectedItem(targets.frames());threads.setValue(targets.threads());if(running())status.setText("Profile is pending; Restart applies it with output muted.");});
        timer=new javax.swing.Timer(100,e->render());timer.start();
    }
    private static JPanel row(Component... items){JPanel panel=new JPanel(new FlowLayout(FlowLayout.LEFT,5,3));for(Component item:items)panel.add(item);return panel;}
    private void loadSettings(){Object value=Ui.settings.get("live_targets");if(value instanceof String names){targets.siren.setSelected(names.contains("siren"));targets.horn.setSelected(names.contains("car_horn"));}targets.bell.setSelected(Boolean.TRUE.equals(Ui.settings.get("live_bell")));Object profile=Ui.settings.get("profile");if(profile instanceof Number n)targets.profile.setSelectedIndex(Math.max(0,Math.min(2,n.intValue())));blocks.setSelectedItem(targets.frames());threads.setValue(targets.threads());select(inputs,Ui.settings.get("input_device"));select(outputs,Ui.settings.get("output_device"));targets.updateState();}
    private static void select(JComboBox<AudioEngine.Device> combo,Object name){for(int i=0;i<combo.getItemCount();i++)if(combo.getItemAt(i).toString().equals(name)){combo.setSelectedIndex(i);break;}}
    void selectFile(Path path){file=path;source.setText("File simulation: "+path.getFileName());source.setToolTipText(path.toString());}
    void refreshDevices(){Object in=inputs.getSelectedItem(),out=outputs.getSelectedItem();inputs.removeAllItems();outputs.removeAllItems();for(var device:AudioEngine.devices(true))inputs.addItem(device);for(var device:AudioEngine.devices(false))outputs.addItem(device);select(inputs,in==null?null:in.toString());select(outputs,out==null?null:out.toString());status.setText(Ui.t(inputs.getItemCount()==0?"no.mic":"device.refreshed"));}
    boolean running(){return engine!=null&&engine.isRunning();}
    private void active(boolean value){start.setEnabled(!value);stop.setEnabled(value);for(Component control:new Component[]{inputs,outputs,refresh,fileButton,mic})control.setEnabled(!value);updateOutputControl();}
    private void updateOutputControl(){audible.setEnabled(running()&&outputs.getItemCount()>0&&ai.isSelected()&&!targets.extraction().isEmpty());}
    void start(){
        if(app.taskBusy()){status.setText(Ui.t("wait.test"));return;}if(!targets.any()){status.setText("Select an extraction target or experimental bell recognition.");return;}if(file==null&&inputs.getSelectedItem()==null){status.setText(Ui.t("no.mic"));return;}
        spectrum.clear();app.prepareLive();ai.setSelected(true);audible.setSelected(false);latest.set(null);for(var plot:new PlotPanel[]{inputPlot,outputPlot,sirenPlot,hornPlot})plot.setData(null,null);
        engine=new AudioEngine(root,this);engine.setGain(volume.getValue()/100.0);engine.setTargetSounds(targets.extraction(),targets.bell.isSelected(),targets.independent());activeFrames=(Integer)blocks.getSelectedItem();activeThreads=(Integer)threads.getValue();
        engine.start((AudioEngine.Device)inputs.getSelectedItem(),(AudioEngine.Device)outputs.getSelectedItem(),file,activeThreads,activeFrames);active(true);
    }
    private void restart(){if(restarting)return;if(!running()){start();return;}restarting=true;AudioEngine previous=engine;stop();Thread waiter=new Thread(()->{try{previous.awaitStopped(4000);}catch(InterruptedException ignored){}SwingUtilities.invokeLater(()->{restarting=false;if(!previous.isRunning())start();});},"safe-profile-restart");waiter.setDaemon(true);waiter.start();}
    void stop(){audible.setSelected(false);if(engine!=null)engine.close();updateOutputControl();}
    void mute(){audible.setSelected(false);if(engine!=null)engine.mute();status.setText(Ui.t("muted"));}
    public boolean wantsStems(){return true;}
    public void update(float[] raw,float[] extracted,AudioEngine.Metrics metrics){latest.set(new Frame(raw,extracted,null,null,metrics));}
    public void snapshot(float[] raw,float[] combined,float[] siren,float[] horn,AudioEngine.Metrics metrics){latest.set(new Frame(raw,combined,siren,horn,metrics));}
    public void status(String value){SwingUtilities.invokeLater(()->status.setText(value));}
    public void finished(String value){SwingUtilities.invokeLater(()->{active(false);audible.setSelected(false);status.setText(value);app.refreshResults();});}
    private void render(){
        Frame frame=latest.getAndSet(null);
        if(frame!=null){inputPlot.setData(envelope(frame.raw()),null);outputPlot.setData(targets.extraction().isEmpty()?null:envelope(frame.extracted()),null);sirenPlot.setData(frame.siren()==null?null:envelope(frame.siren()),null);hornPlot.setData(frame.horn()==null?null:envelope(frame.horn()),null);for(PlotPanel plot:new PlotPanel[]{inputPlot,outputPlot,sirenPlot,hornPlot})plot.timeline(frame.raw().length/2.0/44100);spectrum.add(frame.raw());var m=frame.metrics();
            level.setText(String.format(Locale.ROOT,Ui.t("levels.live"),db(m.inputRms()),db(m.outputRms()),m.deadlineMisses(),m.underruns(),m.limiterSamples()));timing.setText(String.format(Locale.ROOT,Ui.t("stats.live"),m.modelMs(),m.ipcMs(),m.afterReadMs(),m.inputQueueMs(),m.outputQueueMs()));
            resources.setText(Double.isFinite(m.cpuBackend())?String.format(Locale.ROOT,Ui.t("resource.extract"),m.cpuBackend(),m.rssBackend()/1048576,Ui.t("e2e.unverified")):Ui.t("resource.paused"));
        }
        if(engine!=null){BellBackend.Score score=engine.bellScore();String state=engine.bellStatus();if(score!=null&&ai.isSelected()&&running()){bellState.setText(String.format(Locale.ROOT,Ui.t("bell.stats"),score.bell(),score.modelMs(),score.resampleMs(),score.cpuPercent(),score.rssBytes()/1048576,score.skippedWindows()));bellState.setToolTipText(String.format(Locale.ROOT,"Context 975 ms; latest input frame %d; request+queue %.2f ms; result age %.2f s | resample scale %.5f",score.inputEndFrame(),score.softwareWindowMs(),(System.nanoTime()-score.receivedNanos())/1e9,score.resampleScale()));}else bellState.setText("Bicycle bell: "+state);}
        var os=java.lang.management.ManagementFactory.getPlatformMXBean(com.sun.management.OperatingSystemMXBean.class);long now=System.nanoTime(),cpu=os.getProcessCpuTime();if(wallTime!=0&&now-wallTime>=500_000_000L){double usage=(cpu-javaTime)*100.0/(now-wallTime);javaState.setText(String.format(Locale.ROOT,"Java CPU %.1f%% (one core=100%%), heap %.1f MiB | active %d frames / %d threads",usage,(Runtime.getRuntime().totalMemory()-Runtime.getRuntime().freeMemory())/1048576.0,activeFrames,activeThreads));wallTime=now;javaTime=cpu;}else if(wallTime==0){wallTime=now;javaTime=cpu;}
    }
    private static double db(double value){return 20*Math.log10(Math.max(value,1e-6));}
    private static java.util.List<java.util.List<Double>> envelope(float[] data){var values=new ArrayList<java.util.List<Double>>();for(int i=0;i<data.length/2;i++)values.add(java.util.List.of((double)data[i*2],(double)data[i*2]));return values;}
    @Override public void close(){timer.stop();stop();if(!Boolean.getBoolean("lab.testMode")){Ui.settings.put("live_targets",targets.extraction());Ui.settings.put("live_bell",targets.bell.isSelected());Ui.settings.put("profile",targets.profile.getSelectedIndex());if(inputs.getSelectedItem()!=null)Ui.settings.put("input_device",inputs.getSelectedItem().toString());if(outputs.getSelectedItem()!=null)Ui.settings.put("output_device",outputs.getSelectedItem().toString());}}
}
