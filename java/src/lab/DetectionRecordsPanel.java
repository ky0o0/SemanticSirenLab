package lab;
import javax.swing.*;
import java.awt.*;
import java.nio.file.*;
import java.util.*;
import java.util.List;

/** Actual detector history and offline parameter experiments; no models or device APIs. */
final class DetectionRecordsPanel extends JPanel implements AutoCloseable {
    private final Path root;private final boolean experiment;private final JComboBox<DetectionRecord> records=new JComboBox<>();private final JLabel status=new JLabel(Ui.t("no.data"));
    private final JTextArea details=new JTextArea();private final ScoreTimeline plot=new ScoreTimeline();private final JButton export=new JButton(Ui.t("csv.export"));
    private final JSpinner siren=spin(.35,.01,.99,.01),horn=spin(.35,.01,.99,.01),confirm=spin(2,1,5,1),hold=spin(1.5,.2,10,.1),cooldown=spin(8,1,60,1),ratio=spin(.5,0,1,.05),restore=spin(2,.1,15,.1);
    private WarningReplay.Input measured;private WarningReplay.Result replay;private DetectionRecord selected;private boolean closed,refreshing,exporting;private long generation;private SwingWorker<?,?> loader;private SwingWorker<Void,Void> exportWorker;
    DetectionRecordsPanel(Path root,boolean experiment){
        super(new BorderLayout(6,6));this.root=root;this.experiment=experiment;setBorder(BorderFactory.createEmptyBorder(10,10,10,10));
        JButton refresh=new JButton(Ui.t("d.records.refresh")),analyze=new JButton(Ui.t("d.replay.run")),png=new JButton(Ui.t("save.plot"));JPanel top=new JPanel();top.setLayout(new BoxLayout(top,BoxLayout.Y_AXIS));JButton research=new JButton(Ui.t("research.open"));top.add(experiment?Main.row(refresh,records,export,png):Main.row(refresh,records,export,png,research));research.addActionListener(e->new ResearchBrowser(SwingUtilities.getWindowAncestor(this),root).setVisible(true));top.add(Ui.note(experiment?"d.replay.note":"d.records.note"));
        if(experiment){top.add(Main.row(new JLabel(Ui.t("d.siren.threshold")),siren,new JLabel(Ui.t("d.horn.threshold")),horn,new JLabel(Ui.t("d.confirm")),confirm));top.add(Main.row(new JLabel(Ui.t("d.hold")),hold,new JLabel(Ui.t("d.cooldown")),cooldown,new JLabel(Ui.t("d.ratio")),ratio,new JLabel(Ui.t("d.restore")),restore,analyze));}
        top.add(status);
        // BoxLayout otherwise combines the centered panel defaults with left-aligned
        // notes, moving record controls to the right after long IDs are loaded.
        for(Component child:top.getComponents())if(child instanceof JComponent component)component.setAlignmentX(Component.LEFT_ALIGNMENT);
        add(top,BorderLayout.NORTH);details.setEditable(false);details.setLineWrap(true);details.setWrapStyleWord(true);JSplitPane split=new JSplitPane(JSplitPane.VERTICAL_SPLIT,plot,new JScrollPane(details));split.setResizeWeight(.6);add(split,BorderLayout.CENTER);export.setEnabled(false);
        refresh.addActionListener(e->refresh());records.addActionListener(e->{if(!refreshing)select();});analyze.addActionListener(e->runReplay());export.addActionListener(e->export());png.addActionListener(e->Ui.savePlot(plot));
    }
    private static JSpinner spin(double v,double min,double max,double step){return new JSpinner(new SpinnerNumberModel(v,min,max,step));}
    void refresh(){
        if(closed||refreshing)return;refreshing=true;status.setText(Ui.t("results.loading"));new SwingWorker<List<DetectionRecord>,Void>(){
            protected List<DetectionRecord> doInBackground()throws Exception{return DetectionRecord.scan(root);}
            protected void done(){if(closed)return;try{var result=get();Object old=records.getSelectedItem();records.removeAllItems();for(var item:result)records.addItem(item);if(old instanceof DetectionRecord r)for(int i=0;i<records.getItemCount();i++)if(records.getItemAt(i).id().equals(r.id()))records.setSelectedIndex(i);status.setText(String.format(Ui.t("d.records.count"),result.size()));}catch(Exception failure){status.setText(Ui.t("task.failed")+" · "+failure.getClass().getSimpleName());}finally{refreshing=false;}select();}
        }.execute();
    }
    private void select(){
        long request=++generation;if(loader!=null)loader.cancel(true);selected=(DetectionRecord)records.getSelectedItem();measured=null;replay=null;export.setEnabled(false);plot.input=null;plot.repaint();details.setText("");if(selected==null){status.setText(Ui.t("no.data"));return;}DetectionRecord record=selected;details.setText(Ui.publicText(Json.pretty(record.summary())));status.setText(Ui.t("task.running"));
        loader=new SwingWorker<WarningReplay.Input,Void>(){
            protected WarningReplay.Input doInBackground()throws Exception{return WarningReplay.read(record.scores());}
            protected void done(){if(closed||request!=generation)return;try{measured=get();plot.input=measured;plot.repaint();export.setEnabled(!experiment&&!exporting);double[] model=WarningReplay.statistics(measured,WarningReplay.Row::modelMs),software=WarningReplay.statistics(measured,WarningReplay.Row::softwareMs),cpu=WarningReplay.statistics(measured,WarningReplay.Row::cpu),rss=WarningReplay.statistics(measured,WarningReplay.Row::rss);details.setText(Ui.publicText(Json.pretty(record.summary()))+"\n\n"+String.format(Locale.ROOT,"Observed rows %d\nModel mean / P99 / max: %.3f / %.3f / %.3f ms\nSoftware window mean / P99 / max: %.3f / %.3f / %.3f ms\nBackend CPU mean %.3f%% (one core), RSS max %.3f MiB\nMissing optional fields display NaN, never zero as invented data.\nCSV SHA256 %s",measured.rows().size(),model[0],model[1],model[2],software[0],software[1],software[2],cpu[0],rss[2]/1048576,measured.csvSha256()));details.setCaretPosition(0);status.setText(String.format(Ui.t("d.records.rows"),measured.rows().size()));}catch(Exception failure){status.setText(Ui.t("task.failed")+" · "+failure.getClass().getSimpleName());}}
        };loader.execute();
    }
    private void runReplay(){
        if(measured==null){status.setText(Ui.t("no.data"));return;}
        try{for(JSpinner field:new JSpinner[]{siren,horn,confirm,hold,cooldown,ratio,restore})field.commitEdit();double count=value(confirm);if(count!=Math.rint(count))throw new IllegalArgumentException(Ui.t("d.settings.integral"));var c=new WarningState.Config(value(siren),value(horn),(int)count,value(hold),value(cooldown),value(ratio),value(restore));WarningReplay.Input source=measured;long request=++generation;if(loader!=null)loader.cancel(true);export.setEnabled(false);status.setText(Ui.t("task.running"));loader=new SwingWorker<WarningReplay.Result,Void>(){protected WarningReplay.Result doInBackground(){return WarningReplay.replay(source,c);}protected void done(){if(closed||request!=generation)return;try{replay=get();details.setText(Json.pretty(WarningReplay.metadata(replay)));details.setCaretPosition(0);export.setEnabled(!exporting);status.setText(Ui.t("d.replay.done"));}catch(Exception failure){status.setText(Ui.t("task.failed"));}}};loader.execute();}catch(Exception failure){status.setText(Ui.publicText(failure.getMessage()));}
    }
    private static double value(JSpinner s){return ((Number)s.getValue()).doubleValue();}
    private void export(){
        if(closed||exporting||measured==null||selected==null||experiment&&replay==null)return;
        WarningReplay.Result result=experiment?replay:null;WarningReplay.Input actual=measured;Path source=selected.scores();
        JFileChooser choose=new JFileChooser();choose.setSelectedFile(new java.io.File(experiment?"warning-parameter-replay.csv":"measured-detector-scores.csv"));if(choose.showSaveDialog(this)!=JFileChooser.APPROVE_OPTION)return;
        Path chosen=choose.getSelectedFile().toPath().toAbsolutePath().normalize();Path dest=chosen.getFileName().toString().toLowerCase(Locale.ROOT).endsWith(".csv")?chosen:chosen.resolveSibling(chosen.getFileName()+".csv"),meta=dest.resolveSibling(dest.getFileName()+".json");
        try{protectRecord(source,dest,meta);}catch(Exception failure){status.setText(Ui.publicText(failure.getMessage()));return;}
        boolean replaceCsv=Files.exists(dest),replaceMeta=Files.exists(meta);if((replaceCsv||replaceMeta)&&JOptionPane.showConfirmDialog(this,Ui.t("d.records.overwrite"),Ui.t("csv.export"),JOptionPane.YES_NO_OPTION)!=JOptionPane.YES_OPTION)return;
        exporting=true;export.setEnabled(false);status.setText(Ui.t("task.running"));exportWorker=new SwingWorker<Void,Void>(){
            protected Void doInBackground()throws Exception{exportRecord(source,actual,result,dest,replaceCsv,replaceMeta,this::isCancelled);return null;}
            protected void done(){exporting=false;if(closed)return;export.setEnabled(measured!=null&&(!experiment||replay!=null));try{get();status.setText(Ui.t("d.records.saved"));}catch(Exception failure){Throwable cause=failure.getCause()==null?failure:failure.getCause();status.setText(Ui.publicText(cause.getMessage()));}}
        };exportWorker.execute();
    }
    private static void protectRecord(Path source,Path csv,Path meta)throws java.io.IOException{
        Path folder=source.toAbsolutePath().normalize().getParent();
        for(Path target:List.of(csv,meta)){
            Path normalized=target.toAbsolutePath().normalize();
            if(normalized.startsWith(folder)||Files.exists(normalized.getParent())&&normalized.getParent().toRealPath().startsWith(folder.toRealPath())||Files.exists(target)&&Files.isSameFile(source,target))throw new java.io.IOException(Ui.t("d.records.preserve"));
        }
    }
    static void exportRecord(Path source,WarningReplay.Input actual,WarningReplay.Result result,Path destination,boolean replaceCsv,boolean replaceMeta,java.util.function.BooleanSupplier cancelled)throws Exception{
        Path dest=destination.toAbsolutePath().normalize(),meta=dest.resolveSibling(dest.getFileName()+".json");protectRecord(source,dest,meta);
        if(Files.size(source)>32_000_000)throw new java.io.IOException("Source CSV grew beyond review limit");
        byte[] original=Files.readAllBytes(source);String sourceHash=HexFormat.of().formatHex(java.security.MessageDigest.getInstance("SHA-256").digest(original));
        if(!sourceHash.equals(actual.csvSha256())||result!=null&&!sourceHash.equals(result.csvSha256()))throw new java.io.IOException("Measured source changed after review; export cancelled");
        byte[] csv=result==null?original:WarningReplay.csv(result).getBytes(java.nio.charset.StandardCharsets.UTF_8);
        Map<String,Object> metadata=result==null?new LinkedHashMap<>(Map.of("source_csv_sha256",sourceHash,"scope","Actual measured score rows; no reviewed semantic labels or acoustic response")):new LinkedHashMap<>(WarningReplay.metadata(result));
        metadata.put("exported_csv_sha256",HexFormat.of().formatHex(java.security.MessageDigest.getInstance("SHA-256").digest(csv)));metadata.put("pair_publication","Both files staged, rollback on handled failure/cancellation; not atomic for readers or crash/power-loss. Verify exported_csv_sha256 before use.");
        PairedFileExport.write(new PairedFileExport.Part(dest,csv,replaceCsv),new PairedFileExport.Part(meta,Json.pretty(metadata).getBytes(java.nio.charset.StandardCharsets.UTF_8),replaceMeta),cancelled);
    }
    @Override public void close(){closed=true;generation++;if(loader!=null)loader.cancel(true);if(exportWorker!=null)exportWorker.cancel(true);measured=null;replay=null;plot.input=null;}
    private static final class ScoreTimeline extends JPanel{
        WarningReplay.Input input;ScoreTimeline(){setPreferredSize(new Dimension(600,280));}
        protected void paintComponent(Graphics graphics){super.paintComponent(graphics);Graphics2D g=(Graphics2D)graphics.create();g.setColor(Ui.chartBackground());g.fillRect(0,0,getWidth(),getHeight());g.setColor(Ui.foreground());g.drawString(Ui.t("d.records.plot"),16,22);int l=45,r=getWidth()-20,t=45,b=getHeight()-35;if(input==null){g.drawString(Ui.t("no.data"),l,t+25);g.dispose();return;}double end=input.rows().get(input.rows().size()-1).frame()/44100.;for(int j=0;j<=4;j++){int y=t+(b-t)*j/4;g.setColor(new Color(80,95,110));g.drawLine(l,y,r,y);g.drawString(String.format(Locale.ROOT,"%.2f",1-j/4.),3,y+4);}for(int target=0;target<2;target++){g.setColor(target==0?new Color(67,171,236):new Color(238,156,66));WarningReplay.Row prior=null;int px=0,py=0;for(var row:input.rows()){int x=l+(int)((r-l)*row.frame()/44100./end),y=t+(int)((b-t)*(1-(target==0?row.siren():row.horn())));if(prior!=null&&row.frame()-prior.frame()==WarningBackend.HOP)g.drawLine(px,py,x,y);else g.fillOval(x-2,y-2,4,4);px=x;py=y;prior=row;}}g.setColor(Ui.foreground());g.drawString(String.format(Locale.ROOT,"Siren / Car Horn · 0 → %.3fs · missing contexts break lines",end),l,getHeight()-12);g.dispose();}
    }
}
