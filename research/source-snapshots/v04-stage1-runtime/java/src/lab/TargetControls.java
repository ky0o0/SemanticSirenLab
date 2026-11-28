package lab;
import javax.swing.*;
import java.awt.*;
import java.util.*;
/** Official siren/car-horn extraction targets only. */
final class TargetControls extends JPanel {
    final JCheckBox siren=new JCheckBox(Ui.t("target.siren"),true),horn=new JCheckBox(Ui.t("target.horn"));
    final JComboBox<String> strategy=new JComboBox<>(new String[]{Ui.t("strategy.joint"),Ui.t("strategy.independent")});
    final JComboBox<String> profile=new JComboBox<>(new String[]{Ui.t("profile.lowlatency"),Ui.t("profile.balanced"),Ui.t("profile.lowpower")});
    final JCheckBox history=new JCheckBox(Ui.t("startup.experimental"),false);
    final JTextArea state=new JTextArea(4,20);
    TargetControls(){this(false);}
    TargetControls(boolean fileMode){super();setLayout(new BoxLayout(this,BoxLayout.Y_AXIS));profile.setSelectedIndex(1);add(new JLabel(Ui.t("targets")));add(siren);add(horn);add(new JLabel(Ui.t("strategy")));add(strategy);add(new JLabel(Ui.t("profile")));add(profile);history.setToolTipText(Ui.t("startup.note"));if(fileMode)add(history);JTextArea note=new JTextArea(Ui.t("target.note"),3,20);note.setEditable(false);note.setLineWrap(true);note.setWrapStyleWord(true);note.setOpaque(false);add(note);state.setEditable(false);state.setLineWrap(true);state.setWrapStyleWord(true);state.setOpaque(false);add(state);updateState();
        for(var button:new JCheckBox[]{siren,horn})button.addActionListener(e->updateState());strategy.addActionListener(e->updateState());profile.addActionListener(e->updateState());}
    String extraction(){return siren.isSelected()?(horn.isSelected()?"siren,car_horn":"siren"):(horn.isSelected()?"car_horn":"");}
    boolean independent(){return strategy.getSelectedIndex()==1;}
    boolean any(){return siren.isSelected()||horn.isSelected();}
    int frames(){return new int[]{416,832,1664}[profile.getSelectedIndex()];}
    int threads(){return profile.getSelectedIndex()==2?1:2;}
    void changed(Runnable action){for(var button:new JCheckBox[]{siren,horn})button.addActionListener(e->action.run());strategy.addActionListener(e->action.run());}
    void controlsEnabled(boolean enabled){for(Component c:new Component[]{siren,horn,strategy,profile,history})c.setEnabled(enabled);}
    void updateState(){state.setText((siren.isSelected()?Ui.t("target.siren")+"; ":"")+(horn.isSelected()?Ui.t("target.horn")+"; ":"")+(horn.isSelected()?"\n"+Ui.t("horn.quality.warning"):"")+((siren.isSelected()&&horn.isSelected()&&independent()&&frames()<1664)?"\n"+Ui.t("independent.warning"):""));}
}
