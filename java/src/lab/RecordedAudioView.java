package lab;
import javax.swing.*;
import javax.sound.sampled.*;
import java.awt.*;
import java.nio.file.*;
import java.util.*;
import java.util.List;

/** Streaming file analysis, bounded envelope and sparse actual FFT snapshots; never plays. */
final class RecordedAudioView extends JPanel implements AutoCloseable {
    record Analysis(long frames,List<java.util.List<Double>> envelope,double[][] spectra,double[] snapshotEnds){}
    private final PlotPanel wave=new PlotPanel(Ui.t("d.file.wave"),false);private final SnapshotPlot spectrum=new SnapshotPlot();
    private final JLabel status=new JLabel(Ui.t("no.data"));private final JSlider position=new JSlider(0,0,0);private SwingWorker<Analysis,Void> worker;private long generation;private boolean closed;
    RecordedAudioView(){
        super(new BorderLayout(6,6));JPanel top=new JPanel(new BorderLayout());top.add(status,BorderLayout.NORTH);top.add(position,BorderLayout.SOUTH);add(top,BorderLayout.NORTH);
        JSplitPane split=new JSplitPane(JSplitPane.VERTICAL_SPLIT,wave,spectrum);split.setResizeWeight(.4);add(split,BorderLayout.CENTER);wave.setNames(Ui.t("d.file.left"),null);position.addChangeListener(e->{spectrum.selected=position.getValue();spectrum.repaint();});
    }
    void load(Path file){
        if(closed)return;long request=++generation;if(worker!=null)worker.cancel(true);wave.setData(null,null);spectrum.data=null;spectrum.repaint();status.setText(Ui.t("task.running"));
        worker=new SwingWorker<>(){
            protected Analysis doInBackground()throws Exception{return analyze(file);}
            protected void done(){if(closed||request!=generation)return;try{Analysis a=get();wave.setData(a.envelope(),null);wave.timeline(a.frames()/44100.);spectrum.data=a;spectrum.selected=0;position.setMaximum(a.spectra().length-1);position.setValue(0);status.setText(String.format(Ui.t("d.file.analysis"),a.frames()/44100.,a.spectra().length));spectrum.repaint();}catch(Exception failure){status.setText(Ui.t("task.failed")+" · "+failure.getClass().getSimpleName());}}
        };worker.execute();
    }
    static Analysis analyze(Path file)throws Exception{
        try(AudioInputStream raw=AudioSystem.getAudioInputStream(file.toFile());AudioInputStream in=AudioSystem.getAudioInputStream(AudioEngine.STEREO,raw)){
            long frames=in.getFrameLength();if(frames<=0||frames>600L*44100)throw new IllegalArgumentException("File analysis requires known PCM length <=600s");
            int bins=(int)Math.min(1600,frames),snapshots=(int)Math.min(128,Math.max(1,(frames+2047)/2048));double[] min=new double[bins],max=new double[bins],ends=new double[snapshots];Arrays.fill(min,1);Arrays.fill(max,-1);double[][] spectra=new double[snapshots][];float[] ring=new float[4096];byte[] block=new byte[8192];long seen=0;int at=0,snapshot=0;
            while(true){if(Thread.currentThread().isInterrupted())throw new InterruptedException("File analysis cancelled");int n=in.read(block);if(n<0)break;if(n==0||n%4!=0)throw new IllegalArgumentException("Invalid PCM read");
                for(int i=0;i<n;i+=4){if(seen>=frames)throw new IllegalArgumentException("PCM length changed");float left=(short)((block[i]&255)|(block[i+1]<<8))/32768f,right=(short)((block[i+2]&255)|(block[i+3]<<8))/32768f;int bin=(int)(seen*bins/frames);min[bin]=Math.min(min[bin],left);max[bin]=Math.max(max[bin],left);ring[at*2]=left;ring[at*2+1]=right;at=(at+1)%2048;seen++;
                    long target=Math.min(2048,frames)+(snapshots==1?0:snapshot*(frames-Math.min(2048,frames))/(snapshots-1));
                    if(snapshot<snapshots&&seen>=target){float[] window=new float[4096];int valid=(int)Math.min(2048,seen),start=(at-valid+2048)%2048;for(int j=0;j<valid;j++){int p=(start+j)%2048;window[(2048-valid+j)*2]=ring[p*2];window[(2048-valid+j)*2+1]=ring[p*2+1];}spectra[snapshot]=SpectralPanel.periodogram(window);ends[snapshot]=seen/44100.;snapshot++;}
                }
            }
            if(seen!=frames||snapshot!=snapshots)throw new IllegalArgumentException("Incomplete file analysis");List<java.util.List<Double>> envelope=new ArrayList<>();for(int i=0;i<bins;i++)envelope.add(java.util.List.of(min[i],max[i]));return new Analysis(frames,List.copyOf(envelope),spectra,ends);
        }
    }
    void theme(){if(spectrum.data!=null)status.setText(String.format(Ui.t("d.file.analysis"),spectrum.data.frames()/44100.,spectrum.data.spectra().length));repaint();}
    void clear(){generation++;if(worker!=null)worker.cancel(true);wave.setData(null,null);spectrum.data=null;spectrum.repaint();status.setText(Ui.t("no.data"));}
    @Override public void close(){closed=true;clear();}
    private static final class SnapshotPlot extends JPanel{
        Analysis data;int selected;SnapshotPlot(){setPreferredSize(new Dimension(600,300));}
        protected void paintComponent(Graphics graphics){super.paintComponent(graphics);Graphics2D g=(Graphics2D)graphics.create();g.setColor(Ui.chartBackground());g.fillRect(0,0,getWidth(),getHeight());g.setColor(Ui.foreground());g.drawString(Ui.t("d.file.snapshot"),12,20);if(data==null){g.drawString(Ui.t("no.data"),30,55);g.dispose();return;}
            int l=48,r=getWidth()-20,t=45,m=getHeight()/2,b=getHeight()-35;int chosen=Math.min(selected,data.spectra().length-1);double[] db=data.spectra()[chosen];g.setColor(new Color(83,176,247));int px=l,py=m;
            for(int i=0;i<db.length&&i*44100./2048<=8000;i++){int x=l+(int)((r-l)*i*44100./2048/8000),y=t+(int)((m-t)*Math.max(0,Math.min(1,-db[i]/120)));g.drawLine(px,py,x,y);px=x;py=y;}
            for(int col=0;col<data.spectra().length;col++)for(int y=0;y<96;y++){int bin=(int)Math.round((95-y)/95.*8000*2048/44100);float level=(float)Math.max(0,Math.min(1,(data.spectra()[col][bin]+110)/90));g.setColor(Color.getHSBColor(.67f-level*.67f,.85f,.15f+level*.85f));int x1=l+(r-l)*col/data.spectra().length,x2=l+(r-l)*(col+1)/data.spectra().length,y1=m+12+(b-m-12)*y/96,y2=m+12+(b-m-12)*(y+1)/96;g.fillRect(x1,y1,Math.max(1,x2-x1),Math.max(1,y2-y1));}
            g.setColor(Ui.foreground());g.drawString(String.format(Locale.ROOT,"FFT 2048 Hann · mono mean · 0–8kHz · dBFS/Hz · end %.3fs",data.snapshotEnds()[chosen]),l,t-7);g.drawString(String.format(Ui.t("d.file.sparse"),data.frames()/44100.),l,getHeight()-10);g.drawLine(l+(r-l)*chosen/data.spectra().length,m+12,l+(r-l)*chosen/data.spectra().length,b);g.dispose();
        }
    }
}
