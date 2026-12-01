package lab;
import javax.swing.*;
import java.awt.event.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.atomic.*;
/** Actual Live preparation button with a plainly labelled, owned protocol fixture.
 * Manual lease release controls the cleanup boundary; no AI/mic/audio starts. */
public final class DetectorRetryGuiD132 {
 static Object field(Object value,String name)throws Exception{var f=value.getClass().getDeclaredField(name);f.setAccessible(true);return f.get(value);}
 public static void main(String[] args)throws Exception{
  Path root=Path.of(args[0]).toAbsolutePath().normalize(),out=Path.of(args[1]),fixture=root.resolve(".runtime/idle-worker-d132/gui-root");if(Files.exists(out))throw new IllegalArgumentException("Preserve GUI evidence");
  System.setProperty("lab.testMode","true");System.setProperty("lab.startMuted","true");System.setProperty("lab.warningSettingsTest","d132-gui-"+UUID.randomUUID());
  AtomicInteger builds=new AtomicInteger(),clicks=new AtomicInteger();AtomicReference<Process> owned=new AtomicReference<>();List<Process> children=new java.util.concurrent.CopyOnWriteArrayList<>();
  DetectorService models=new DetectorService(stop->{WarningRuntime r=new WarningRuntime(fixture,stop,DetectorServiceTest.command(1,1,false));Process p=(Process)field(r,"process");owned.set(p);children.add(p);builds.incrementAndGet();return r;});models.preload();
  long until=System.nanoTime()+5_000_000_000L;while(!models.ready()&&System.nanoTime()<until)Thread.sleep(5);if(!models.ready())throw new AssertionError("Protocol fixture startup failed");
  AtomicReference<DetectorService.Lease> lease=new AtomicReference<>(models.acquire(()->false));AtomicBoolean injected=new AtomicBoolean(),queued=new AtomicBoolean(),released=new AtomicBoolean(),closed=new AtomicBoolean();
  Ui.initialize(root);SwingUtilities.invokeAndWait(()->{try{
   DetectionWindow window=new DetectionWindow(root);((DetectorService)field(window,"models")).close();var serviceField=DetectionWindow.class.getDeclaredField("models");serviceField.setAccessible(true);serviceField.set(window,models);
   window.setTitle("D132 PROTOCOL FIXTURE - NO AI / MICROPHONE / SOUND");JMenuBar bar=new JMenuBar();JLabel banner=new JLabel("Virtual protocol only | follow steps1, actual Prepare button,2,3");JButton exit=new JButton("1 Exit owned worker"),drain=new JButton("2 Finish cleanup"),save=new JButton("3 Save and close");drain.setEnabled(false);save.setEnabled(false);bar.add(exit);bar.add(drain);bar.add(save);bar.add(banner);window.setJMenuBar(bar);
   Runnable close=()->{if(!closed.compareAndSet(false,true))return;boolean passed=injected.get()&&queued.get()&&released.get()&&builds.get()==2&&models.ready()&&clicks.get()>0;
    window.dispatchEvent(new WindowEvent(window,WindowEvent.WINDOW_CLOSING));
    new Thread(()->{try{long deadline=System.nanoTime()+3_000_000_000L;while(children.stream().anyMatch(Process::isAlive)&&System.nanoTime()<deadline)Thread.sleep(5);Files.createDirectories(out.getParent());Files.writeString(out,Json.pretty(Map.of("passed",passed&&children.stream().noneMatch(Process::isAlive),"actual_live_prepare_button_actions",clicks.get(),"pending_explicit_retry_observed",queued.get(),"cleanup_released",released.get(),"factory_builds",builds.get(),"owned_protocol_children_released",children.stream().noneMatch(Process::isAlive),"new_AI_calls",0,"physical_microphone_opened",false,"physical_audio_opened",false,"scope","Actual Live UI button and status, manually held virtual protocol lease; not hardware/model acceptance")));}catch(Exception e){throw new RuntimeException(e);}},"d132-gui-report").start();};
   exit.addActionListener(event->{exit.setEnabled(false);new Thread(()->{try{Process p=owned.get();if(p==null||p.pid()!=models.pid())throw new AssertionError("Not own factory process");p.destroyForcibly();p.waitFor();models.state();injected.set(true);SwingUtilities.invokeLater(()->banner.setText("FAILED / lease held | click actual Prepare / Retry model in Live"));}catch(Exception e){throw new RuntimeException(e);}},"d132-gui-owned-exit").start();});
   ((JButton)field(window,"prepareModel")).addActionListener(event->{clicks.incrementAndGet();SwingUtilities.invokeLater(()->{try{queued.set((boolean)field(models,"retryRequested"));drain.setEnabled(queued.get());banner.setText(queued.get()?"Explicit retry queued | click2 Finish cleanup":"Retry not queued");}catch(Exception e){throw new RuntimeException(e);}});});
   drain.addActionListener(event->{models.release(lease.getAndSet(null),false);released.set(true);drain.setEnabled(false);banner.setText("Cleanup returned | wait for model ready (protocol only)");});
   javax.swing.Timer ready=new javax.swing.Timer(100,event->{if(released.get()&&builds.get()==2&&models.ready()){save.setEnabled(true);banner.setText("READY after one explicit retry | click3 Save and close");}});ready.start();
   save.addActionListener(event->{ready.stop();close.run();});javax.swing.Timer timeout=new javax.swing.Timer(120000,event->{ready.stop();close.run();});timeout.setRepeats(false);timeout.start();window.addWindowListener(new WindowAdapter(){public void windowClosed(WindowEvent e){timeout.stop();ready.stop();models.close();}});window.setVisible(true);
  }catch(Exception e){models.close();throw new RuntimeException(e);}});
 }
}
