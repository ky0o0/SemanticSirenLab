package lab;

import java.io.IOException;
import java.util.ArrayList;
import java.util.List;

/** Small display-only Markdown subset. Source is always escaped; no links or resource tags. */
final class ResearchMarkdown {
    static final int MAX_CHARACTERS=200_000, MAX_LINES=4096, MAX_TABLE_ROWS=200, MAX_COLUMNS=16;
    private ResearchMarkdown(){}

    static String render(String source,boolean dark)throws IOException{
        if(source==null||source.length()>MAX_CHARACTERS)throw new IOException("Research report text limit exceeded");
        String[] lines=source.split("\\R",-1);
        if(lines.length>MAX_LINES)throw new IOException("Research report line limit exceeded");
        String foreground=dark?"#e5ebf4":"#1f2d41",background=dark?"#0d141f":"#ffffff";
        String border=dark?"#465469":"#b5c1d1",codeBackground=dark?"#202c3c":"#edf2f8";
        StringBuilder out=new StringBuilder("<html><head><style>");
        out.append("body { font-family: Dialog; font-size: 12pt; color: ").append(foreground)
            .append("; background-color: ").append(background).append("; margin: 14px; }")
            .append("h1 { font-size: 20pt; margin-top: 8px; margin-bottom: 14px; }")
            .append("h2 { font-size: 16pt; margin-top: 20px; margin-bottom: 10px; }")
            .append("h3,h4,h5,h6 { font-size: 13pt; margin-top: 16px; }")
            .append("p { margin-top: 7px; margin-bottom: 10px; }")
            .append("td,th { border: 1px solid ").append(border).append("; padding: 5px; vertical-align: top; }")
            .append("th { background-color: ").append(codeBackground).append("; }")
            .append("code,pre { font-family: Monospaced; background-color: ").append(codeBackground).append("; }")
            .append("blockquote { margin-left: 16px; margin-right: 8px; }")
            .append("</style></head><body>");
        StringBuilder paragraph=new StringBuilder();
        boolean fenced=false;
        for(int i=0;i<lines.length;i++){
            String line=lines[i],trim=line.strip();
            if(trim.startsWith("```")){
                flush(out,paragraph);
                out.append(fenced?"</pre>":"<pre>");fenced=!fenced;continue;
            }
            if(fenced){out.append(escape(line)).append('\n');continue;}
            if(trim.isEmpty()){flush(out,paragraph);continue;}
            List<String> header=cells(trim);
            if(header!=null&&i+1<lines.length&&separator(lines[i+1],header.size())){
                flush(out,paragraph);out.append("<table width='100%' cellspacing='0' cellpadding='5'>");
                row(out,header,true);i++;
                int count=0;
                while(i+1<lines.length&&count<MAX_TABLE_ROWS){
                    List<String> next=cells(lines[i+1]);
                    if(next==null||next.size()!=header.size())break;
                    row(out,next,false);i++;count++;
                }
                out.append("</table>");continue;
            }
            int hashes=0;while(hashes<trim.length()&&trim.charAt(hashes)=='#')hashes++;
            if(hashes>=1&&hashes<=6&&hashes<trim.length()&&trim.charAt(hashes)==' '){
                flush(out,paragraph);out.append("<h").append(hashes).append('>').append(inline(trim.substring(hashes+1)))
                    .append("</h").append(hashes).append('>');continue;
            }
            if(trim.startsWith("> ")){flush(out,paragraph);out.append("<blockquote>").append(inline(trim.substring(2))).append("</blockquote>");continue;}
            if(trim.startsWith("- ")||trim.startsWith("* ")){flush(out,paragraph);out.append("<p>&#8226; ").append(inline(trim.substring(2))).append("</p>");continue;}
            if(paragraph.length()>0)paragraph.append(' ');
            paragraph.append(trim);
        }
        if(fenced)out.append("</pre>");
        flush(out,paragraph);out.append("</body></html>");
        if(out.length()>2_000_000)throw new IOException("Formatted research report limit exceeded");
        return out.toString();
    }

    private static void flush(StringBuilder out,StringBuilder paragraph){
        if(paragraph.length()>0){out.append("<p>").append(inline(paragraph.toString())).append("</p>");paragraph.setLength(0);}
    }

    private static List<String> cells(String line){
        String trim=line.strip();if(!trim.contains("|"))return null;
        if(trim.startsWith("|"))trim=trim.substring(1);
        if(trim.endsWith("|"))trim=trim.substring(0,trim.length()-1);
        String[] parts=trim.split("\\|",-1);if(parts.length<2||parts.length>MAX_COLUMNS)return null;
        List<String> result=new ArrayList<>(parts.length);for(String part:parts)result.add(part.strip());return result;
    }

    private static boolean separator(String line,int columns){
        List<String> parts=cells(line);if(parts==null||parts.size()!=columns)return false;
        for(String part:parts)if(!part.matches(":?-{3,}:?"))return false;return true;
    }

    private static void row(StringBuilder out,List<String> cells,boolean header){
        String tag=header?"th":"td";out.append("<tr>");
        for(String cell:cells)out.append('<').append(tag).append('>').append(inline(cell)).append("</").append(tag).append('>');
        out.append("</tr>");
    }

    private static String inline(String source){
        StringBuilder out=new StringBuilder();
        for(int i=0;i<source.length();){
            boolean code=source.charAt(i)=='`',bold=source.startsWith("**",i);
            if(code||bold){
                String mark=code?"`":"**",tag=code?"code":"strong";int next=source.indexOf(mark,i+mark.length());
                if(next>=0){out.append('<').append(tag).append('>').append(escape(source.substring(i+mark.length(),next))).append("</").append(tag).append('>');i=next+mark.length();continue;}
            }
            appendEscaped(out,source.charAt(i++));
        }
        return out.toString();
    }

    private static String escape(String source){StringBuilder out=new StringBuilder();for(int i=0;i<source.length();i++)appendEscaped(out,source.charAt(i));return out.toString();}
    private static void appendEscaped(StringBuilder out,char ch){
        switch(ch){case '&'->out.append("&amp;");case '<'->out.append("&lt;");case '>'->out.append("&gt;");case '"'->out.append("&quot;");case '\''->out.append("&#39;");default->out.append(ch);}
    }
}
