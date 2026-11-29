package lab;

import javax.swing.*;
import java.awt.*;
import java.io.*;
import java.nio.file.*;
import java.security.*;
import java.util.*;
import java.util.function.*;

/** Explicit registered local scenarios; metadata is not human-reviewed event ground truth. */
final class PresetAudio {
    record Entry(String id,String file,String sha256,double seconds,String kind,java.util.List<String> name,java.util.List<String> category,java.util.List<String> purpose){
        boolean custom(){return id.equals("custom");}
        String title(){return custom()?Ui.t("preset.custom"):localized(name);}
        String categoryText(){return localized(category);}String purposeText(){return localized(purpose);}
        String kindText(){return Ui.t(kind.equals("mixture")?"preset.mixture":"preset.recording");}
        @Override public String toString(){return custom()?title():title()+String.format(Locale.ROOT," · %.2f s",seconds);}
    }
    static final Entry CUSTOM=new Entry("custom","","",0,"recording",java.util.List.of("","",""),java.util.List.of("","",""),java.util.List.of("","",""));
    record Catalog(java.util.List<Entry> entries,String defaultId){Entry defaultEntry(){return entries.stream().filter(e->e.id().equals(defaultId)).findFirst().orElseThrow();}}
    private static String localized(java.util.List<String> values){return values.get(Ui.language.equals("ja")?1:Ui.language.equals("en")?2:0);}
    private static java.util.List<String> strings(Object value)throws IOException{if(!(value instanceof java.util.List<?> list)||list.size()!=3)throw new IOException("Preset translations must contain three values");java.util.List<String> out=new ArrayList<>();for(Object item:list){if(!(item instanceof String s)||s.isBlank()||s.length()>600)throw new IOException("Invalid preset text");out.add(s);}return java.util.List.copyOf(out);}
    static Catalog load(Path root)throws IOException{
        Path path=root.resolve("config/preset-audio.json");if(!Files.isRegularFile(path)||Files.size(path)>200000)throw new IOException("Preset catalog missing or too large");Object parsed=Json.parse(Files.readString(path));if(!(parsed instanceof Map<?,?> data)||!(data.get("entries") instanceof java.util.List<?> rows)||rows.size()<8||rows.size()>40)throw new IOException("Invalid preset catalog");
        ArrayList<Entry> entries=new ArrayList<>();Set<String> ids=new HashSet<>();
        for(Object raw:rows){if(!(raw instanceof Map<?,?> row))throw new IOException("Invalid preset row");String id=Objects.toString(row.get("id"),""),file=Objects.toString(row.get("file"),""),sha=Objects.toString(row.get("sha256"),""),kind=Objects.toString(row.get("kind"),"");if(!id.matches("[a-z0-9_-]{1,80}")||id.equals("custom")||!ids.add(id)||!sha.matches("[a-f0-9]{64}")||!Set.of("recording","mixture").contains(kind)||!(row.get("seconds") instanceof Number n)||!Double.isFinite(n.doubleValue())||n.doubleValue()<=0||n.doubleValue()>600)throw new IOException("Invalid preset identity, digest or duration");safePath(root,file);entries.add(new Entry(id,file,sha,n.doubleValue(),kind,strings(row.get("name")),strings(row.get("category")),strings(row.get("purpose"))));}
        String defaultId=Objects.toString(data.get("default_id"),"");if(!ids.contains(defaultId))throw new IOException("Preset default not registered");return new Catalog(java.util.List.copyOf(entries),defaultId);
    }
    static Path safePath(Path root,String file)throws IOException{
        Path relative=Path.of(file);if(relative.isAbsolute()||!file.startsWith("samples/")||file.contains("\\")||Arrays.asList(file.split("/")).contains(".."))throw new IOException("Preset must stay inside samples");Path base=root.toAbsolutePath().normalize(),path=base.resolve(relative).normalize();if(!path.startsWith(base.resolve("samples")))throw new IOException("Preset path escaped samples");if(Files.exists(path)&&(!Files.isRegularFile(path)||!path.toRealPath().startsWith(base.toRealPath().resolve("samples"))))throw new IOException("Preset symlink or invalid file");return path;
    }
    static Path verify(Path root,Entry entry,BooleanSupplier cancelled)throws Exception{
        if(entry.custom())throw new IOException("Custom input is not a registered preset");Path path=safePath(root,entry.file());if(!Files.isRegularFile(path))throw new IOException(Ui.t("preset.missing"));MessageDigest digest=MessageDigest.getInstance("SHA-256");try(InputStream in=Files.newInputStream(path)){byte[] block=new byte[65536];int n;while((n=in.read(block))>=0){if(cancelled.getAsBoolean()||Thread.currentThread().isInterrupted())throw new InterruptedException("Preset load cancelled");digest.update(block,0,n);}}if(!HexFormat.of().formatHex(digest.digest()).equals(entry.sha256()))throw new IOException(Ui.t("preset.hash.failed"));return path;
    }
    static final class Renderer extends DefaultListCellRenderer {
        @Override public Component getListCellRendererComponent(JList<?> list,Object value,int index,boolean selected,boolean focus){JLabel label=(JLabel)super.getListCellRendererComponent(list,value,index,selected,focus);if(value instanceof Entry entry){if(index<0||entry.custom())label.setText(entry.toString());else label.setText("<html><div style='width:340px'><b>"+escape(entry.title())+"</b> · "+String.format(Locale.ROOT,"%.2f s",entry.seconds())+" · "+escape(entry.kindText())+"<br>"+escape(Ui.t("preset.category"))+": "+escape(entry.categoryText())+"<br>"+escape(Ui.t("preset.purpose"))+": "+escape(entry.purposeText())+"</div></html>");label.setBorder(BorderFactory.createEmptyBorder(5,6,5,6));}return label;}
        private static String escape(String value){return value.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;").replace("\"","&quot;");}
    }
}
