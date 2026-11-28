package lab;
import javax.swing.*;
import javax.swing.table.*;
import java.awt.*;
import java.nio.file.*;
import java.util.*;
import java.util.regex.*;

final class ResultsPanel extends JPanel {
    private final Path root;private final DefaultTableModel model;
    private final JTable table;private final TableRowSorter<DefaultTableModel> sorter;
    private final java.util.List<Path> files=new ArrayList<>();private final JLabel status=new JLabel("尚未读取记录");
    private final JTextArea details=new JTextArea();private final JTextField filter=new JTextField(22);
    private final JComboBox<String> metric=new JComboBox<>(new String[]{"P99 ms","RTF","CPU %","录音轨 SI-SDRi dB"});
    private final Chart chart=new Chart();private boolean loading;
    private static final String[] COLUMNS={"实验路径","模拟队列判定","SNR dB","输入模式","均值 ms","P50 ms","P95 ms","P99 ms","最大 ms","RTF","CPU % 单核","RSS MiB","超预算","录音轨 SI-SDRi dB","目标声音","策略","运行配置","铃识别 ms","铃原始最高分","源数据划分"};
    ResultsPanel(Path root){
        super(new BorderLayout(10,10));this.root=root;setBorder(BorderFactory.createEmptyBorder(16,16,16,16));
        model=new DefaultTableModel(COLUMNS,0){@Override public boolean isCellEditable(int r,int c){return false;}};
        table=new JTable(model);sorter=new TableRowSorter<>(model);table.setRowSorter(sorter);table.setAutoResizeMode(JTable.AUTO_RESIZE_OFF);table.setRowHeight(28);
        table.setDefaultRenderer(Object.class,new DefaultTableCellRenderer(){@Override public java.awt.Component getTableCellRendererComponent(JTable table,Object value,boolean selected,boolean focus,int row,int col){Object display=value instanceof Number n?String.format(Locale.ROOT,"%.3f",n.doubleValue()):value instanceof String text?Ui.literal(text):value;return super.getTableCellRendererComponent(table,display,selected,focus,row,col);}});
        for(int col=2;col<COLUMNS.length;col++)if(col!=3&&col<14||col==17||col==18)sorter.setComparator(col,(a,b)->Double.compare(((Number)a).doubleValue(),((Number)b).doubleValue()));
        table.getColumnModel().getColumn(0).setPreferredWidth(340);for(int c=1;c<COLUMNS.length;c++)table.getColumnModel().getColumn(c).setPreferredWidth(c==1?190:c==3?150:105);
        JButton refresh=new JButton("刷新真实记录"),export=new JButton("导出当前表 CSV…"),open=new JButton("打开所选数据目录");
        JButton png=new JButton(Ui.t("save.plot"));png.addActionListener(e->Ui.savePlot(chart));JPanel top=new JPanel(new BorderLayout());top.add(Main.row(refresh,new JLabel("筛选"),filter,metric,export,open,png),BorderLayout.NORTH);top.add(status,BorderLayout.SOUTH);add(top,BorderLayout.NORTH);
        details.setEditable(false);details.setFont(new Font(Font.MONOSPACED,Font.PLAIN,11));details.setLineWrap(true);
        JSplitPane lower=new JSplitPane(JSplitPane.HORIZONTAL_SPLIT,chart,new JScrollPane(details));lower.setResizeWeight(.55);
        JSplitPane split=new JSplitPane(JSplitPane.VERTICAL_SPLIT,new JScrollPane(table),lower);split.setResizeWeight(.55);add(split,BorderLayout.CENTER);
        refresh.addActionListener(e->refresh());export.addActionListener(e->export());open.addActionListener(e->open());metric.addActionListener(e->chart.repaint());
        filter.getDocument().addDocumentListener(new javax.swing.event.DocumentListener(){public void insertUpdate(javax.swing.event.DocumentEvent e){change();}public void removeUpdate(javax.swing.event.DocumentEvent e){change();}public void changedUpdate(javax.swing.event.DocumentEvent e){change();}private void change(){sorter.setRowFilter(RowFilter.regexFilter("(?i)"+Pattern.quote(filter.getText())));chart.repaint();}});
        table.getSelectionModel().addListSelectionListener(e->{if(!e.getValueIsAdjusting())showSelection();});
    }
    static Map<String,Path> resultFiles(Path root)throws java.io.IOException{
        Map<String,Path> result=new TreeMap<>();
        // 迁移包保留research/data；本机存在原始experiments时优先使用，避免重复统计。
        for(String base:new String[]{"research/data","experiments"}){
            Path folder=root.resolve(base);if(!Files.isDirectory(folder))continue;
            try(var walk=Files.walk(folder,7)){
                for(Path path:walk.filter(p->p.getFileName().toString().equals("summary.json")||p.getFileName().toString().equals("reference_metrics.json")).sorted().toList()){
                    if(path.getFileName().toString().equals("summary.json")&&Files.isRegularFile(path.resolveSibling("reference_metrics.json")))continue;
                    result.put(folder.relativize(path.getParent()).toString(),path);
                }
            }
        }return result;
    }
    @SuppressWarnings("unchecked") void refresh(){
        if(loading)return;loading=true;status.setText(Ui.t("results.loading"));
        new SwingWorker<java.util.List<Entry>,Void>(){
            private final java.util.List<String> warnings=new ArrayList<>();
            protected java.util.List<Entry> doInBackground()throws Exception{
                var entries=new ArrayList<Entry>();
                    for(Path path:resultFiles(root).values()){
                        try{if(Files.size(path)>2_000_000)throw new IllegalArgumentException("Summary too large");Object parsed=Json.parse(Files.readString(path));if(parsed instanceof Map<?,?> map){Map<String,Object> s=(Map<String,Object>)map;
                            Object[] row={root.relativize(path.getParent()).toString(),assessment(s),s.get("snr_db"),pick(s,"input_mode","channels_mode","case"),pick(s,"mean_ms","inference_mean_ms"),pick(s,"p50_ms"),pick(s,"p95_ms","inference_p95_ms"),pick(s,"p99_ms"),pick(s,"max_ms","inference_max_ms"),pick(s,"rtf","compute_rtf"),pick(s,"backend_cpu_mean_one_core_pct","cpu_mean_one_core_pct","process_cpu_percent_one_core","cpu_one_core_pct"),mib(pick(s,"backend_rss_peak","rss_peak","rss_bytes","rss_max")),s.get("deadline_misses"),pick(s,"component_reference_si_sdr_improvement_db","reference_si_sdr_improvement_db"),text(pick(s,"requested_target_types","targets")),pick(s,"extraction_strategy","strategy","independent"),s.get("profile"),s.get("classifier_mean_ms"),bellScore(s),s.get("source_partition")};entries.add(new Entry(path,row));}
                            else throw new IllegalArgumentException("JSON root must be an object");
                        }catch(Exception invalid){warnings.add(root.relativize(path)+": "+invalid.getClass().getSimpleName());}
                    }
                return entries;
            }
            protected void done(){try{var entries=get();model.setRowCount(0);files.clear();for(Entry item:entries){files.add(item.path());model.addRow(item.values());}status.setText(String.format(Ui.t("results.loaded"),entries.size(),warnings.size()));status.setToolTipText(warnings.isEmpty()?null:String.join("; ",warnings));chart.repaint();}catch(Exception e){status.setText("读取失败："+e.getMessage());}finally{loading=false;}}
        }.execute();
    }
    private record Entry(Path path,Object[] values){}
    static String assessment(Map<String,Object> values){
        Object queue=values.get("simulated_queue_overflow_events");
        for(String key:new String[]{"simulated_queue_overflow_events","dropped_blocks","protocol_errors","crashes"})
            if(values.get(key)instanceof Number n&&n.doubleValue()>0)return "不满足（存在超限/错误）";
        return queue instanceof Number?"满足；尾延迟仍需评估":"未做队列容量判定";
    }
    private static String text(Object v){return v instanceof java.util.List<?> list?String.join(",",list.stream().map(Object::toString).toList()):v==null?null:v.toString();}
    private static Object bellScore(Map<String,Object> s){Object v=s.get("classifier_max_scores");return v instanceof Map<?,?> m?m.get("bicycle_bell"):null;}
    private static Object pick(Map<String,Object> data,String... keys){for(String key:keys)if(data.get(key)!=null)return data.get(key);return null;}
    private static Object mib(Object value){return value instanceof Number n?n.doubleValue()/1048576:null;}
    private void showSelection(){int at=table.getSelectedRow();if(at<0)return;Path file=files.get(table.convertRowIndexToModel(at));try{details.setText(Ui.publicText(file+"\n\n"+Files.readString(file)));details.setCaretPosition(0);}catch(Exception e){details.setText(e.toString());}}
    private void open(){int row=table.getSelectedRow();if(row<0){status.setText("请先选择一条记录");return;}try{Desktop.getDesktop().open(files.get(table.convertRowIndexToModel(row)).getParent().toFile());}catch(Exception e){status.setText(e.toString());}}
    private void export(){
        JFileChooser choose=new JFileChooser();choose.setSelectedFile(new java.io.File("results.csv"));if(choose.showSaveDialog(this)!=JFileChooser.APPROVE_OPTION)return;Path to=choose.getSelectedFile().toPath();
        if(Files.exists(to)&&JOptionPane.showConfirmDialog(this,"覆盖目标CSV？","导出",JOptionPane.YES_NO_OPTION)!=JOptionPane.YES_OPTION)return;
        StringBuilder csv=new StringBuilder("\ufeff");append(csv,COLUMNS);for(int row=0;row<table.getRowCount();row++){String[] values=new String[table.getColumnCount()];for(int col=0;col<values.length;col++){Object value=table.getValueAt(row,col);values[col]=value==null?"":value.toString();}append(csv,values);}
        try{Files.writeString(to,csv);status.setText("已导出 "+table.getRowCount()+" 条当前筛选记录："+to);}catch(Exception e){status.setText(e.toString());}
    }
    private static void append(StringBuilder out,String[] values){for(int i=0;i<values.length;i++){if(i>0)out.append(',');out.append('"').append(values[i].replace("\"","\"\"")).append('"');}out.append('\n');}
    private final class Chart extends JPanel{
        Chart(){setPreferredSize(new Dimension(550,240));}
        @Override protected void paintComponent(Graphics graphics){
            super.paintComponent(graphics);Graphics2D g=(Graphics2D)graphics.create();g.setColor(Ui.chartBackground());g.fillRoundRect(0,0,getWidth(),getHeight(),12,12);g.setColor(Ui.foreground());g.drawString(Ui.t("results.measured")+" · "+metric.getSelectedItem(),16,24);
            int column=new int[]{7,9,10,13}[metric.getSelectedIndex()];var values=new ArrayList<Double>();var labels=new ArrayList<String>();
            for(int i=0;i<table.getRowCount()&&values.size()<12;i++){Object cell=table.getValueAt(i,column);if(cell instanceof Number n&&Double.isFinite(n.doubleValue())){values.add(n.doubleValue());String path=table.getValueAt(i,0).toString();labels.add(path.substring(Math.max(0,path.length()-28)));}}
            if(values.isEmpty()){g.drawString(Ui.t("no.data"),20,60);g.dispose();return;}
            double max=Math.max(1,values.stream().mapToDouble(Math::abs).max().orElse(1));int h=Math.max(10,(getHeight()-52)/values.size());
            boolean negative=values.stream().anyMatch(v->v<0);int available=Math.max(20,getWidth()-330),zero=negative?220+available/2:220;
            g.setColor(Color.GRAY);g.drawLine(zero,35,zero,getHeight()-6);
            for(int i=0;i<values.size();i++){double value=values.get(i);int y=40+i*h;g.setColor(Ui.foreground());String label=labels.get(i);while(label.length()>1&&g.getFontMetrics().stringWidth(label)>198)label=label.substring(1);g.drawString(label,12,y+12);g.setColor(value>=0?new Color(59,218,173):new Color(247,173,83));int width=(int)(available*(negative?.5:1)*Math.abs(value)/max);g.fillRect(value<0?zero-width:zero,y+2,Math.max(1,width),Math.max(3,h-5));g.setColor(Ui.foreground());g.drawString(String.format(Locale.ROOT,"%.3f",value),Math.max(225,getWidth()-90),y+13);}g.dispose();
        }
    }
}
