package lab;

import javax.swing.*;
import javax.imageio.ImageIO;
import java.awt.*;
import java.awt.image.BufferedImage;
import java.nio.file.*;
import java.io.*;
import java.util.*;

/** Read-only, bounded access to explicitly published research artifacts; never starts AI or audio. */
final class ResearchBrowser extends JDialog {
    record Study(String key,String report,String summary,String csv,String figure){@Override public String toString(){return Ui.t(key);}}
    static final java.util.List<Study> STUDIES=java.util.List.of(
        new Study("research.boundary.sensitivity","docs/BOUNDARY_SENSITIVITY_R101_ZH.md","research/data/boundary-r101/analysis.json","research/data/boundary-r101/summary.csv","research/data/boundary-r101/boundary.png"),
        new Study("research.causal.ablation","docs/CAUSAL_ABLATION_R100_ZH.md","research/data/causal-r100/analysis.json","research/data/causal-r100/summary.csv","research/data/causal-r100/ablation.png"),
        new Study("research.japan.extension","docs/JAPAN_ADAPTIVE_R98_ZH.md","research/data/japan-r98/publication.json","research/data/japan-r98/cross-source.csv","research/data/japan-r98/cross-source-final.png"),
        new Study("research.japan.adaptive","docs/JAPAN_ADAPTIVE_R95_ZH.md","research/data/japan-r95/publication.json","research/data/japan-r95/sensitivity/summary.csv","research/data/japan-r95/sensitivity/sensitivity.png"),
        new Study("research.adaptive.sensitivity","docs/ADAPTIVE_SENSITIVITY_R94_ZH.md","research/data/adaptive-r94/publication.json","research/data/adaptive-r94/summary.csv","research/data/adaptive-r94/sensitivity.png"),
        new Study("research.adaptive","docs/ADAPTIVE_D92_ZH.md","research/data/adaptive-d92/publication.json","research/data/adaptive-d92/comparison.csv","research/data/adaptive-d92/comparison.png"),
        new Study("research.hearing.current","docs/DEFAULTS_D90.md","research/data/defaults-d90/publication.json","research/data/defaults-d90/hearing-levels.csv","research/data/defaults-d90/aligned-timeline.png"),
        new Study("research.hearing.baseline","docs/HEARING_SIMULATION_V070_ZH.md","research/data/hearing-d87/publication.json","research/data/hearing-d87/hearing-levels.csv","research/data/hearing-d87/aligned-timeline.png"),
        new Study("research.simulation","docs/SIMULATION_V060.md","research/data/simulation-v060/render.json","research/data/simulation-v060/scores.csv","research/figures/simulation-v060-actual.png"),
        new Study("research.japan","docs/JAPAN_INPUT_V055.md","research/data/japan-input-v055/summary.json","research/data/japan-input-v055/windows.csv","research/figures/japan-input-v055.png"),
        new Study("research.hop","docs/SHORT_HOP_V054.md","research/data/short-hop-v054/summary.json","research/data/short-hop-v054/configuration-summary.csv","research/figures/short-hop-v054.png"),
        new Study("research.taxonomy","docs/TARGET_TAXONOMY_V054.md","research/data/target-taxonomy-v054/summary.json","research/data/target-taxonomy-v054/existing-source-coverage.csv","")
    );
    private static final Set<String> ALLOWED=new HashSet<>();
    static{for(Study s:STUDIES)for(String path:java.util.List.of(s.report(),s.summary(),s.csv(),s.figure()))if(!path.isEmpty())ALLOWED.add(path);}
    record Loaded(Study study,String report,String summary,String csv,BufferedImage image,String reportHtml){}
    private final Path root;private final JComboBox<Study> studies=new JComboBox<>(STUDIES.toArray(Study[]::new));
    private final JEditorPane report=reportPane();private final JTextArea summary=text(),csv=text();private final JLabel figure=new JLabel(),status=new JLabel();private final JButton export=new JButton(Ui.t("csv.export"));
    private SwingWorker<Loaded,Void> worker;private SwingWorker<Void,Void> exportWorker;private Loaded loaded;private boolean closed,exporting;private long generation;
    ResearchBrowser(Window owner,Path root){
        super(owner,Ui.t("research.open"),ModalityType.MODELESS);this.root=root;setDefaultCloseOperation(DISPOSE_ON_CLOSE);setLayout(new BorderLayout(6,6));
        JPanel top=new JPanel(new BorderLayout());top.add(Main.row(studies,export),BorderLayout.NORTH);top.add(Ui.note("research.note"),BorderLayout.CENTER);top.add(status,BorderLayout.SOUTH);add(top,BorderLayout.NORTH);
        JTabbedPane tabs=new JTabbedPane();tabs.addTab(Ui.t("research.report"),new JScrollPane(report));tabs.addTab(Ui.t("research.summary"),new JScrollPane(summary));tabs.addTab("CSV",new JScrollPane(csv));tabs.addTab(Ui.t("research.figure"),new JScrollPane(figure));add(tabs,BorderLayout.CENTER);
        studies.addActionListener(e->select());export.addActionListener(e->exportCsv());setMinimumSize(new Dimension(700,500));setSize(Math.min(1000,Toolkit.getDefaultToolkit().getScreenSize().width-40),Math.min(780,Toolkit.getDefaultToolkit().getScreenSize().height-60));setLocationRelativeTo(owner);Ui.apply(getContentPane());select();
    }
    private static JTextArea text(){JTextArea area=new JTextArea();area.setEditable(false);area.setLineWrap(true);area.setWrapStyleWord(true);return area;}
    private static JEditorPane reportPane(){JEditorPane pane=new JEditorPane("text/html","");pane.setEditable(false);pane.putClientProperty(JEditorPane.HONOR_DISPLAY_PROPERTIES,Boolean.TRUE);return pane;}
    static Path allowedPath(Path root,String name,long limit)throws IOException{
        if(!ALLOWED.contains(name))throw new IOException("Unpublished research path rejected");Path file=root.resolve(name).normalize();if(!file.toRealPath().startsWith(root.toRealPath())||!Files.isRegularFile(file)||Files.size(file)>limit)throw new IOException("Research artifact missing, external or too large");return file;
    }
    static Loaded load(Path root,Study study)throws Exception{
        if(!STUDIES.contains(study))throw new IOException("Unknown research study");String report=Files.readString(allowedPath(root,study.report(),200_000)),summary=Files.readString(allowedPath(root,study.summary(),2_000_000)),csv=Files.readString(allowedPath(root,study.csv(),2_000_000));BufferedImage image=null;
        if(!study.figure().isEmpty()){
            BufferedImage source=ImageIO.read(allowedPath(root,study.figure(),10_000_000).toFile());if(source==null)throw new IOException("Invalid research figure");double scale=Math.min(1,Math.min(900./source.getWidth(),620./source.getHeight()));image=new BufferedImage(Math.max(1,(int)(source.getWidth()*scale)),Math.max(1,(int)(source.getHeight()*scale)),BufferedImage.TYPE_INT_RGB);Graphics2D g=image.createGraphics();try{g.setRenderingHint(RenderingHints.KEY_INTERPOLATION,RenderingHints.VALUE_INTERPOLATION_BICUBIC);g.drawImage(source,0,0,image.getWidth(),image.getHeight(),null);}finally{g.dispose();}
        }
        return new Loaded(study,report,summary,csv,image,ResearchMarkdown.render(report,Ui.dark));
    }
    private void select(){
        long request=++generation;if(worker!=null)worker.cancel(true);loaded=null;export.setEnabled(false);status.setText(Ui.t("results.loading"));report.setText("");summary.setText("");csv.setText("");figure.setIcon(null);figure.setText("");Study study=(Study)studies.getSelectedItem();
        worker=new SwingWorker<>(){protected Loaded doInBackground()throws Exception{return load(root,study);}protected void done(){if(closed||request!=generation)return;try{loaded=get();report.setText(loaded.reportHtml());summary.setText(loaded.summary());csv.setText(loaded.csv());for(javax.swing.text.JTextComponent area:new javax.swing.text.JTextComponent[]{report,summary,csv})area.setCaretPosition(0);if(loaded.image()!=null)figure.setIcon(new ImageIcon(loaded.image()));else figure.setText(Ui.t("research.no.figure"));status.setText(Ui.t("research.loaded"));export.setEnabled(!exporting);}catch(Exception failure){status.setText(Ui.publicText(failure.toString()));}}};worker.execute();
    }
    private void exportCsv(){
        Loaded snapshot=loaded;if(snapshot==null||exporting||closed)return;JFileChooser choose=new JFileChooser();choose.setSelectedFile(Path.of(snapshot.study().csv()).getFileName().toFile());if(choose.showSaveDialog(this)!=JFileChooser.APPROVE_OPTION)return;Path selected=choose.getSelectedFile().toPath();final Path target=selected.getFileName().toString().toLowerCase(Locale.ROOT).endsWith(".csv")?selected:selected.resolveSibling(selected.getFileName()+".csv");
        try{protectSources(root,target);boolean approved=Files.exists(target);if(approved&&JOptionPane.showConfirmDialog(this,Ui.t("sim.overwrite"),Ui.t("csv.export"),JOptionPane.YES_NO_OPTION)!=JOptionPane.YES_OPTION)return;exporting=true;export.setEnabled(false);
            exportWorker=new SwingWorker<Void,Void>(){protected Void doInBackground()throws Exception{exportSnapshot(root,snapshot,target,approved,this::isCancelled);return null;}protected void done(){exporting=false;if(closed)return;try{get();status.setText(Ui.t("sim.exported")+": "+target.getFileName());}catch(Exception failure){status.setText(Ui.publicText(failure.toString()));}finally{export.setEnabled(loaded!=null);}}};exportWorker.execute();
        }catch(Exception failure){status.setText(Ui.publicText(failure.toString()));}
    }
    private static void protectSources(Path root,Path target)throws IOException{for(String name:ALLOWED){Path source=root.resolve(name);if(target.toAbsolutePath().normalize().equals(source.toAbsolutePath().normalize())||Files.exists(target)&&Files.exists(source)&&Files.isSameFile(target,source))throw new IOException(Ui.t("sim.source.protected"));}}
    static void exportSnapshot(Path root,Loaded snapshot,Path target,boolean approved,java.util.function.BooleanSupplier cancelled)throws IOException{protectSources(root,target);SafeFileExport.write(snapshot.csv().getBytes(java.nio.charset.StandardCharsets.UTF_8),target,approved,cancelled);}
    @Override public void dispose(){closed=true;generation++;if(worker!=null)worker.cancel(true);if(exportWorker!=null)exportWorker.cancel(true);super.dispose();}
}
