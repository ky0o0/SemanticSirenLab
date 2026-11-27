package lab;
import java.util.*;
/** 小型JSON读取/写入，仅用于本地研究结果，避免引入第三方Java框架。 */
final class Json {
    private final String text;private int at,depth;
    private Json(String text){this.text=text;}
    static Object parse(String text){Json p=new Json(text);Object v=p.value();p.space();if(p.at!=text.length())throw new IllegalArgumentException("Trailing JSON");return v;}
    private void space(){while(at<text.length()&&Character.isWhitespace(text.charAt(at)))at++;}
    private char next(){if(at>=text.length())throw new IllegalArgumentException("Incomplete JSON");return text.charAt(at++);}
    private Object value(){if(++depth>128)throw new IllegalArgumentException("JSON nesting limit");try{return readValue();}finally{depth--;}}
    private Object readValue(){
        space();char c=next();
        if(c=='{'){Map<String,Object> result=new LinkedHashMap<>();space();if(at<text.length()&&text.charAt(at)=='}'){at++;return result;}do{space();if(next()!='"')throw new IllegalArgumentException("JSON key");String key=string();space();if(next()!=':')throw new IllegalArgumentException("JSON colon");result.put(key,value());space();char end=next();if(end=='}')return result;if(end!=',')throw new IllegalArgumentException("JSON comma");}while(true);}
        if(c=='['){List<Object> result=new ArrayList<>();space();if(at<text.length()&&text.charAt(at)==']'){at++;return result;}do{result.add(value());space();char end=next();if(end==']')return result;if(end!=',')throw new IllegalArgumentException("JSON comma");}while(true);}
        if(c=='"')return string();
        int start=at-1;while(at<text.length()&&",]} \r\n\t".indexOf(text.charAt(at))<0)at++;String token=text.substring(start,at);
        return switch(token){case "true"->true;case "false"->false;case "null"->null;default->{if(!token.matches("-?(0|[1-9][0-9]*)(\\.[0-9]+)?([eE][+-]?[0-9]+)?"))throw new IllegalArgumentException("JSON number");double n=Double.parseDouble(token);if(!Double.isFinite(n))throw new IllegalArgumentException("Nonfinite JSON number");yield n;}};
    }
    private String string(){StringBuilder out=new StringBuilder();while(true){char c=next();if(c=='"')return out.toString();if(c=='\\'){char e=next();if(e=='u'){if(at+4>text.length())throw new IllegalArgumentException("JSON unicode");out.append((char)Integer.parseInt(text.substring(at,at+4),16));at+=4;}else out.append(switch(e){case 'n'->'\n';case 'r'->'\r';case 't'->'\t';case 'b'->'\b';case 'f'->'\f';case '"','\\','/'->e;default->throw new IllegalArgumentException("JSON escape");});}else{if(c<32)throw new IllegalArgumentException("JSON control");out.append(c);}}}
    static String stringify(Object value){
        if(value==null)return "null";
        if(value instanceof String s){StringBuilder out=new StringBuilder("\"");for(char c:s.toCharArray()){if(c=='"'||c=='\\')out.append('\\').append(c);else if(c<32)out.append(String.format(Locale.ROOT,"\\u%04x",(int)c));else out.append(c);}return out.append('"').toString();}
        if(value instanceof Number n)return Double.isFinite(n.doubleValue())?n.toString():"null";
        if(value instanceof Boolean)return value.toString();
        if(value instanceof Map<?,?> map){StringJoiner out=new StringJoiner(",","{","}");map.forEach((k,v)->out.add(stringify(k.toString())+":"+stringify(v)));return out.toString();}
        if(value instanceof Collection<?> items){StringJoiner out=new StringJoiner(",","[","]");for(Object item:items)out.add(stringify(item));return out.toString();}
        throw new IllegalArgumentException("Unsupported JSON type");
    }
    static String pretty(Object value){return pretty(value,0);}
    private static String pretty(Object value,int depth){
        String pad="  ".repeat(depth),inner=pad+"  ";
        if(value instanceof Map<?,?> m&&!m.isEmpty()){StringJoiner out=new StringJoiner(",\n","{\n","\n"+pad+"}");m.forEach((k,v)->out.add(inner+stringify(k.toString())+": "+pretty(v,depth+1)));return out.toString();}
        if(value instanceof Collection<?> items&&!items.isEmpty()){StringJoiner out=new StringJoiner(",\n","[\n","\n"+pad+"]");for(Object item:items)out.add(inner+pretty(item,depth+1));return out.toString();}
        return stringify(value);
    }
}
