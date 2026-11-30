package lab;
import javax.swing.*;
import java.awt.*;
import java.nio.file.*;
import java.util.*;

/** Localized UI resources and project-local settings; never restores audible output. */
final class Ui {
    static String settingsWarning="";static String language="zh";static boolean dark=true;static Map<String,Object> settings=new LinkedHashMap<>();
    private static Map<String,Object> catalog=Map.of();private static final Map<String,String> aliases=new HashMap<>();
    static boolean ready(){return root!=null;}
    /** Keep user-profile paths out of on-screen logs; original files remain unchanged. */
    static String publicText(String text){
        if(text==null)return "";
        if(root!=null)text=text.replace(root.toString(),"<PROJECT>").replace(root.toString().replace('\\','/'),"<PROJECT>");
        String home=System.getProperty("user.home","");
        if(!home.isEmpty())text=text.replace(home,"<USER_HOME>").replace(home.replace('\\','/'),"<USER_HOME>");
        return text;
    }
    static final Set<String> missing=new TreeSet<>();private static Path root;
    @SuppressWarnings("unchecked") static void initialize(Path folder)throws Exception{
        root=folder;catalog=(Map<String,Object>)Json.parse(Files.readString(root.resolve("config/locales.json")));aliases.clear();
        for(var entry:catalog.entrySet())if(entry.getValue() instanceof java.util.List<?> list)for(Object item:list)aliases.put(item.toString(),entry.getKey());
        if(!Boolean.getBoolean("lab.testMode"))try{Path file=root.resolve(".runtime/ui-settings.json");if(Files.isRegularFile(file))settings=(Map<String,Object>)Json.parse(Files.readString(file));}catch(Exception invalid){settingsWarning="UI settings could not be read; defaults restored ("+invalid.getClass().getSimpleName()+")";settings=new LinkedHashMap<>();}
        language=Objects.toString(settings.getOrDefault("language","zh"));if(!Set.of("zh","ja","en").contains(language))language="zh";dark=!Boolean.FALSE.equals(settings.get("dark"));applyDefaults();
    }
    static String t(String key){Object value=catalog.get(key);if(value instanceof java.util.List<?> list&&list.size()==3)return list.get(language.equals("ja")?1:language.equals("en")?2:0).toString();missing.add(key);return key;}
    static String literal(String value){if(value==null)return null;String key=aliases.get(value);return key==null?value:t(key);}
    static JTextArea note(String key){JTextArea text=new JTextArea(t(key),2,50);text.setLineWrap(true);text.setWrapStyleWord(true);text.setEditable(false);text.setOpaque(false);return text;}
    static Color background(){return dark?new Color(22,28,38):new Color(244,247,251);}
    static Color foreground(){return dark?new Color(229,235,244):new Color(31,45,65);}
    static Color chartBackground(){return dark?new Color(17,26,39):Color.WHITE;}
    private static Font interfaceFont(int style,int size){
        String family=language.equals("ja")?"Yu Gothic UI":language.equals("en")?"Segoe UI":"Microsoft YaHei UI";
        // Standard Swing style fonts preserve the preferred face with composite glyph fallback.
        // Keep fallback while returning an ordinary Font, so LAF updates do not
        // replace an intentional heading size just because it is a UIResource.
        return javax.swing.text.StyleContext.getDefaultStyleContext().getFont(family,style,size).deriveFont(style,(float)size);
    }
    static void applyDefaults(){
        String laf="com.formdev.flatlaf."+(dark?"FlatDarkLaf":"FlatLightLaf");
        if(UIManager.getLookAndFeel()==null||!UIManager.getLookAndFeel().getClass().getName().equals(laf))try{UIManager.setLookAndFeel(laf);}catch(Exception missingLaf){try{UIManager.setLookAndFeel(UIManager.getCrossPlatformLookAndFeelClassName());}catch(Exception ignored){}}
        Locale.setDefault(language.equals("ja")?Locale.JAPAN:language.equals("en")?Locale.US:Locale.SIMPLIFIED_CHINESE);
        Font font=interfaceFont(Font.PLAIN,12);
        for(Object key:UIManager.getDefaults().keySet().toArray())if(key.toString().endsWith(".font"))UIManager.put(key,font);
        for(String key:new String[]{"Panel.background","TabbedPane.background","Viewport.background","ScrollPane.background","Table.background","List.background","TextArea.background","TextField.background","ComboBox.background","Spinner.background"})UIManager.put(key,background());
        for(String key:new String[]{"Label.foreground","Button.foreground","CheckBox.foreground","Table.foreground","TextArea.foreground","TextField.foreground","List.foreground","ComboBox.foreground"})UIManager.put(key,foreground());
        UIManager.put("Table.selectionBackground",dark?new Color(34,78,108):new Color(197,222,248));UIManager.put("Table.selectionForeground",foreground());
    }
    static void apply(Component component){SwingUtilities.updateComponentTreeUI(component);applyRecursive(component);}
    private static void applyRecursive(Component component){
        if(component instanceof JComponent jc){
            if(component instanceof JPanel||component instanceof JTabbedPane||component instanceof JScrollPane||component instanceof JViewport){component.setBackground(background());component.setForeground(foreground());}
            if(component.getFont()!=null&&!component.getFont().getFamily().equals(Font.MONOSPACED))component.setFont(interfaceFont(component.getFont().getStyle(),component.getFont().getSize()));
            if(component instanceof JComboBox<?>||component instanceof JSpinner||component instanceof JTable||component instanceof JList<?>||component instanceof JSlider){component.setBackground(background());component.setForeground(foreground());}
            if(component instanceof JLabel label){bindText(label);label.setForeground(foreground());}
            if(component instanceof AbstractButton button){String base=Objects.toString(button.getClientProperty("ui.base"),button.getText());button.putClientProperty("ui.base",base);button.setText(literal(base));button.setBackground(background());button.setForeground(Boolean.TRUE.equals(button.getClientProperty("ui.danger"))?new Color(225,83,92):foreground());}
            if(component instanceof javax.swing.text.JTextComponent text){if(!text.isEditable()&&text.getCaret() instanceof javax.swing.text.DefaultCaret caret)caret.setUpdatePolicy(javax.swing.text.DefaultCaret.NEVER_UPDATE);text.setBackground(dark?new Color(13,20,31):Color.WHITE);text.setForeground(foreground());text.setCaretColor(foreground());if(!text.isEditable()&&aliases.containsKey(text.getText()))text.setText(literal(text.getText()));}
            if(component instanceof JTable table)for(int i=0;i<table.getColumnCount();i++){var column=table.getColumnModel().getColumn(i);column.setHeaderValue(literal(Objects.toString(column.getHeaderValue())));}
            if(component instanceof JComboBox<?> combo&&combo.getItemCount()>0&&combo.getItemAt(0) instanceof String)translateCombo(combo);
            if(component instanceof JTabbedPane tabs)for(int i=0;i<tabs.getTabCount();i++)tabs.setTitleAt(i,literal(tabs.getTitleAt(i)));
        }
        if(component instanceof Container container)for(Component child:container.getComponents())applyRecursive(child);
        if(component instanceof TargetControls controls)controls.updateState();
        component.repaint();
    }
    @SuppressWarnings({"rawtypes","unchecked"}) private static void translateCombo(JComboBox<?> combo){int selected=combo.getSelectedIndex();var listeners=combo.getActionListeners();for(var listener:listeners)combo.removeActionListener(listener);DefaultComboBoxModel model=new DefaultComboBoxModel();for(int i=0;i<combo.getItemCount();i++)model.addElement(literal(combo.getItemAt(i).toString()));((JComboBox)combo).setModel(model);combo.setSelectedIndex(selected);for(var listener:listeners)combo.addActionListener(listener);}
    static void savePlot(JComponent component){JFileChooser choose=new JFileChooser();choose.setSelectedFile(new java.io.File("measured-plot.png"));if(choose.showSaveDialog(component)!=JFileChooser.APPROVE_OPTION)return;Path to=choose.getSelectedFile().toPath();if(Files.exists(to)&&JOptionPane.showConfirmDialog(component,"Overwrite PNG?",t("save.plot"),JOptionPane.YES_NO_OPTION)!=JOptionPane.YES_OPTION)return;try{java.awt.image.BufferedImage image=new java.awt.image.BufferedImage(Math.max(1,component.getWidth()),Math.max(1,component.getHeight()),java.awt.image.BufferedImage.TYPE_INT_ARGB);Graphics2D g=image.createGraphics();component.printAll(g);g.dispose();javax.imageio.ImageIO.write(image,"png",to.toFile());}catch(Exception failure){JOptionPane.showMessageDialog(component,failure.toString());}}
    private static void bindText(JLabel label){
        if(!Boolean.TRUE.equals(label.getClientProperty("ui.bound"))){label.putClientProperty("ui.bound",true);label.putClientProperty("ui.base",label.getText());label.addPropertyChangeListener("text",event->{if(Boolean.TRUE.equals(label.getClientProperty("ui.translating")))return;String raw=Objects.toString(event.getNewValue(),"");label.putClientProperty("ui.base",raw);String translated=literal(raw);if(!translated.equals(raw)){label.putClientProperty("ui.translating",true);label.setText(translated);label.putClientProperty("ui.translating",false);}});}
        String value=Objects.toString(label.getClientProperty("ui.base"),"");label.putClientProperty("ui.translating",true);label.setText(literal(value));label.putClientProperty("ui.translating",false);
    }
    static void save(){if(Boolean.getBoolean("lab.testMode")||root==null)return;try{settings.put("language",language);settings.put("dark",dark);Files.createDirectories(root.resolve(".runtime"));Path temp=root.resolve(".runtime/ui-settings.partial");Files.writeString(temp,Json.pretty(settings));Files.move(temp,root.resolve(".runtime/ui-settings.json"),StandardCopyOption.REPLACE_EXISTING);}catch(Exception ignored){}}
}
