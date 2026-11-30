package lab;

import javax.swing.*;
import java.awt.*;
import java.nio.file.*;
import java.util.*;
import java.util.List;

/** Check actual renderer glyph coverage for self-language names and mixed-script filenames. */
public final class LanguageGlyphTest {
    public static void main(String[] args)throws Exception{
        System.setProperty("lab.testMode","true");Ui.initialize(Path.of(args[0]));List<String> checks=new ArrayList<>();String[] failure={null};
        SwingUtilities.invokeAndWait(()->{try{
            for(boolean dark:new boolean[]{false,true})for(String language:List.of("en","zh","ja")){
                Ui.dark=dark;Ui.language=language;Ui.applyDefaults();JComboBox<String> selector=new JComboBox<>(new String[]{"中文","日本語","English"});JPanel panel=new JPanel();panel.add(selector);Ui.apply(panel);
                JList<String> popup=new JList<>();popup.setFont(selector.getFont());
                for(int i=0;i<selector.getItemCount();i++){
                    String text=selector.getItemAt(i);Component cell=selector.getRenderer().getListCellRendererComponent(popup,text,i,false,false);
                    if(cell.getFont().canDisplayUpTo(text)!=-1)throw new AssertionError("Missing language-name glyph: "+language+" / "+text+" / "+cell.getFont().getFamily());
                    checks.add(language+" "+(dark?"dark":"light")+": "+text+" renderer glyphs available");
                }
                JLabel filename=new JLabel("录音_録音_café.wav");panel.add(filename);Ui.apply(panel);
                if(filename.getFont().canDisplayUpTo(filename.getText())!=-1)throw new AssertionError("Mixed-script filename glyph missing in "+language);
                checks.add(language+" "+(dark?"dark":"light")+": mixed-script file label glyphs available");
                JLabel heading=new JLabel("Heading");heading.setFont(new Font(Font.DIALOG,Font.BOLD,22));panel.add(heading);
                Ui.apply(panel);Ui.apply(panel);
                if(heading.getFont().getSize()!=22||!heading.getFont().isBold())throw new AssertionError("Heading size/style lost after repeated theme/language application");
                checks.add(language+" "+(dark?"dark":"light")+": custom heading size/style retained across repeated application");
            }
        }catch(Throwable t){failure[0]=t.toString();}});
        Map<String,Object> result=new LinkedHashMap<>();result.put("passed",failure[0]==null);result.put("checks",checks);result.put("failure",failure[0]);result.put("java_runtime",System.getProperty("java.runtime.version"));result.put("scope","Actual fonts/renderer on this Windows host, not a guarantee of installed fonts on all target machines");result.put("new_AI_calls",0);result.put("physical_audio_opened",false);
        Path output=Path.of(args[1]);Files.createDirectories(output.getParent());if(Files.exists(output))throw new IllegalArgumentException("Keep prior proof");Files.writeString(output,Json.pretty(result));
        if(failure[0]!=null)throw new AssertionError(failure[0]);System.out.println("PASS "+checks.size()+" mixed-language glyph checks; no AI/audio");
    }
}
