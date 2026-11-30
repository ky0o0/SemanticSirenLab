package lab;

import javax.swing.*;
import javax.swing.text.*;
import javax.swing.text.html.*;
import java.io.*;
import java.nio.file.*;
import java.util.*;

/** Tests display behavior and untrusted-source boundaries, never executes audio or AI. */
public final class ResearchMarkdownTest {
    private static final List<String> checks=new ArrayList<>();
    private static HTMLDocument parse(String html)throws Exception{
        HTMLEditorKit kit=new HTMLEditorKit();HTMLDocument document=(HTMLDocument)kit.createDefaultDocument();kit.read(new StringReader(html),document,0);return document;
    }
    private static int count(HTMLDocument doc,HTML.Tag tag){int n=0;ElementIterator it=new ElementIterator(doc);for(Element e=it.first();e!=null;e=it.next())if(e.getAttributes().getAttribute(StyleConstants.NameAttribute)==tag)n++;return n;}
    private static void verify(boolean condition,String label){if(!condition)throw new AssertionError(label);checks.add(label);}
    private static void inert(HTMLDocument doc,String label){
        Set<HTML.Tag> blocked=Set.of(HTML.Tag.IMG,HTML.Tag.A,HTML.Tag.OBJECT,HTML.Tag.APPLET,HTML.Tag.FRAME,HTML.Tag.FRAMESET,HTML.Tag.SCRIPT,HTML.Tag.FORM,HTML.Tag.LINK,HTML.Tag.INPUT);
        ElementIterator it=new ElementIterator(doc);
        for(Element e=it.first();e!=null;e=it.next()){
            AttributeSet attrs=e.getAttributes();if(blocked.contains(attrs.getAttribute(StyleConstants.NameAttribute)))throw new AssertionError(label+": active/resource tag");
            for(Object key:List.of(HTML.Attribute.HREF,HTML.Attribute.SRC,HTML.Attribute.BACKGROUND))if(attrs.isDefined(key))throw new AssertionError(label+": URL attribute");
        }
        checks.add(label);
    }
    public static void main(String[] args)throws Exception{
        System.setProperty("lab.testMode","true");Path root=Path.of(args[0]),out=Path.of(args[1]);Ui.initialize(root);
        String source="# 中文・日本語 test\n\n## Section\n\nA **bold** value and `x < 1 & y`。\n\n| Source | Gap |\n|---|---:|\n| Kyoto | +0.01031 dB |\n| City | −1.95043 dB |\n\n- retained failure\n\n```\n<img src='https://invalid.example/image'>\n```\n";
        String html=ResearchMarkdown.render(source,true);HTMLDocument doc=parse(html);String text=doc.getText(0,doc.getLength());
        verify(count(doc,HTML.Tag.H1)==1&&count(doc,HTML.Tag.H2)==1,"headings become document headings");
        verify(count(doc,HTML.Tag.TABLE)==1&&count(doc,HTML.Tag.TR)==3&&count(doc,HTML.Tag.TD)==4,"table headers and numeric cells become a real table");
        verify(text.contains("+0.01031 dB")&&text.contains("−1.95043 dB")&&text.contains("中文・日本語"),"signed measurements and CJK text preserved");
        verify(text.contains("x < 1 & y")&&text.contains("<img src='https://invalid.example/image'>"),"code and fence contents remain literal text");
        inert(doc,"formatted source cannot load images or open links");
        for(String attack:List.of("<img src='https://invalid.example/x'>","<script>alert(1)</script>","<iframe src='file:///private'></iframe>","<object data='file:///private'>test</object>","<style>@import url(https://invalid.example/x);</style>","[click](https://invalid.example/x)","![image](file:///private)","<a href='javascript:bad()'>text</a>","&lt;img src=x&gt;","# <img src=x>\n\n| a | b |\n|---|---|\n| <img src=x> | <form action=x> |")){
            inert(parse(ResearchMarkdown.render(attack,false)),"untrusted variant "+checks.size()+" remains inert");
        }
        try{ResearchMarkdown.render("x".repeat(ResearchMarkdown.MAX_CHARACTERS+1),true);throw new AssertionError("Oversize accepted");}catch(IOException expected){checks.add("over-character-limit report refused");}
        try{ResearchMarkdown.render("\n".repeat(ResearchMarkdown.MAX_LINES),true);throw new AssertionError("Overline accepted");}catch(IOException expected){checks.add("over-line-limit report refused");}
        String largeTable="| a | b |\n|---|---|\n"+"| keep | value |\n".repeat(ResearchMarkdown.MAX_TABLE_ROWS+3);HTMLDocument limited=parse(ResearchMarkdown.render(largeTable,true));
        verify(count(limited,HTML.Tag.TR)==ResearchMarkdown.MAX_TABLE_ROWS+1&&limited.getText(0,limited.getLength()).contains("| keep | value |"),"table structural cap keeps overflow as visible plain text");
        verify(parse(ResearchMarkdown.render("```\n<literal",false)).getText(0,parse(ResearchMarkdown.render("```\n<literal",false)).getLength()).contains("<literal"),"unterminated fence safely closed");
        verify(!ResearchMarkdown.render("# same",true).equals(ResearchMarkdown.render("# same",false)),"light and dark fixed palettes differ");
        for(var study:ResearchBrowser.STUDIES){var loaded=ResearchBrowser.load(root,study);HTMLDocument actual=parse(loaded.reportHtml());inert(actual,study.key()+": real report has no active resource markup");}
        SwingUtilities.invokeAndWait(()->{
            try{JEditorPane pane=new JEditorPane("text/html","");pane.setEditable(false);pane.setText(html);pane.setSize(900,600);verify(pane.getDocument().getText(0,pane.getDocument().getLength()).contains("+0.01031 dB"),"actual Swing HTML pane displays the saved failure value");}
            catch(Exception e){throw new RuntimeException(e);}
        });
        Files.createDirectories(out.getParent());Files.writeString(out,Json.pretty(Map.of("passed",true,"checks",checks,"java_runtime",System.getProperty("java.runtime.version"),"physical_audio_opened",false,"new_AI_calls",0)));
        System.out.println("PASS "+checks.size()+" report formatting/resource-boundary checks; no AI/audio");
    }
}
