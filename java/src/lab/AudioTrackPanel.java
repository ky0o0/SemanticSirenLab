package lab;

import javax.swing.*;
import java.awt.*;
import java.nio.file.*;
import java.util.function.*;

/** An independent track with explicit audition, pause, seek and export. No automatic sound. */
final class AudioTrackPanel extends JPanel implements AutoCloseable {
    final PcmTransport transport;
    private final JLabel label=new JLabel(),time=new JLabel("0:00 / 0:00");
    private final JSlider seek=new JSlider(0,10000,0);
    private final JButton play=new JButton(Ui.t("sim.play")),pause=new JButton(Ui.t("sim.pause")),export=new JButton(Ui.t("sim.export"));
    private final Runnable beforePlay;
    private Consumer<AudioTrackPanel> auditionChanged=track->{};
    private Path source;
    private boolean previous;
    private final String title;
    private boolean updating;
    AudioTrackPanel(String title,PcmTransport transport,Runnable beforePlay,Consumer<Path> exporter){
        super(new BorderLayout(3,3));this.transport=transport;this.beforePlay=beforePlay;this.title=title;
        setBorder(BorderFactory.createTitledBorder(title));add(label,BorderLayout.NORTH);add(Main.row(play,pause,export,time),BorderLayout.CENTER);add(seek,BorderLayout.SOUTH);
        play.addActionListener(e->{beforePlay.run();transport.play(false);auditionChanged.accept(this);});pause.addActionListener(e->{transport.pause();auditionChanged.accept(this);});export.addActionListener(e->{if(source!=null)exporter.accept(source);});
        seek.addChangeListener(e->{if(!updating&&!seek.getValueIsAdjusting()){long frame=(long)(transport.frames()*(seek.getValue()/10000.));boolean playing=transport.playing();beforePlay.run();transport.seek(frame);if(playing&&frame<transport.frames())transport.play(false);auditionChanged.accept(this);}});refresh();
    }
    void load(Path wav,Path original)throws Exception{transport.load(wav);source=original;previous=false;refresh();}
    void markPrevious(){if(source!=null)previous=true;}
    String auditionLabel(){return Ui.literal(title)+(previous?" · "+Ui.t("sim.previous"):"");}
    void onAudition(Consumer<AudioTrackPanel> listener){auditionChanged=listener;}
    void refresh(){updating=true;try{
        if(getBorder() instanceof javax.swing.border.TitledBorder border){
            String localized=Ui.literal(title);
            if(!java.util.Objects.equals(border.getTitle(),localized)){border.setTitle(localized);revalidate();repaint();}
        }
        if(source!=null)label.setText(source.getFileName()+(previous?" · "+Ui.t("sim.previous"):""));long n=transport.frames(),p=transport.position();if(!seek.getValueIsAdjusting())seek.setValue(n==0?0:(int)(10000.*p/n));time.setText(clock(p)+" / "+clock(n));play.setEnabled(source!=null&&!transport.playing());pause.setEnabled(transport.playing());export.setEnabled(source!=null);seek.setEnabled(source!=null);
    }finally{updating=false;}}
    private static String clock(long frames){long seconds=frames/44100;return String.format(java.util.Locale.ROOT,"%d:%02d",seconds/60,seconds%60);}
    @Override public void close(){transport.close();}
}
