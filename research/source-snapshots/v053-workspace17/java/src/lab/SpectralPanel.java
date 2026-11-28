package lab;
import javax.swing.*;
import java.awt.*;
import java.awt.image.BufferedImage;
import java.util.*;
/** Periodograms of actual snapshots, not a continuous recording or synthetic display. */
final class SpectralPanel extends JPanel {
    private final BufferedImage history=new BufferedImage(240,128,BufferedImage.TYPE_INT_RGB);private int column,count;private double[] spectrum;private final long[] time=new long[240];
    SpectralPanel(){setPreferredSize(new Dimension(600,210));setMinimumSize(new Dimension(280,150));}
    static double[] periodogram(float[] stereo){
        int samples=stereo.length/2,n=1;while(n<samples)n*=2;double[] re=new double[n],im=new double[n];double norm=0;
        for(int i=0;i<samples;i++){double hann=.5-.5*Math.cos(2*Math.PI*i/Math.max(1,samples-1));re[i]=(stereo[2*i]+stereo[2*i+1])*.5*hann;norm+=hann*hann;}
        for(int i=1,j=0;i<n;i++){int bit=n>>1;for(;(j&bit)!=0;bit>>=1)j^=bit;j^=bit;if(i<j){double t=re[i];re[i]=re[j];re[j]=t;}}
        for(int length=2;length<=n;length<<=1){double angle=-2*Math.PI/length;for(int at=0;at<n;at+=length)for(int j=0;j<length/2;j++){double c=Math.cos(angle*j),s=Math.sin(angle*j);int a=at+j,b=a+length/2;double vr=re[b]*c-im[b]*s,vi=re[b]*s+im[b]*c;re[b]=re[a]-vr;im[b]=im[a]-vi;re[a]+=vr;im[a]+=vi;}}
        double[] db=new double[n/2+1];for(int i=0;i<db.length;i++)db[i]=10*Math.log10(Math.max(1e-16,(re[i]*re[i]+im[i]*im[i])*(i==0||i==n/2?1:2)/(44100*Math.max(norm,1e-12))));return db;
    }
    void clear(){column=count=0;spectrum=null;Arrays.fill(time,0);repaint();}
    void add(float[] stereo){if(stereo==null||stereo.length<4)return;spectrum=periodogram(stereo);for(int y=0;y<128;y++){double frequency=(127-y)/127.0*8000;int bin=Math.min(spectrum.length-1,(int)Math.round(frequency/22050*(spectrum.length-1)));float level=(float)Math.max(0,Math.min(1,(spectrum[bin]+110)/90));history.setRGB(column,y,Color.HSBtoRGB(.67f-level*.67f,.85f,.15f+level*.85f));}time[column]=System.nanoTime();column=(column+1)%240;count=Math.min(240,count+1);repaint();}
    @Override protected void paintComponent(Graphics graphics){super.paintComponent(graphics);Graphics2D g=(Graphics2D)graphics.create();g.setColor(Ui.chartBackground());g.fillRoundRect(0,0,getWidth(),getHeight(),12,12);g.setColor(Ui.foreground());g.drawString(Ui.t("spectrum.live"),14,22);int left=45,right=getWidth()-15,top=35,middle=Math.max(65,getHeight()/2-5),bottom=getHeight()-24;
        if(spectrum==null){g.drawString(Ui.t("no.data"),left,top+25);g.dispose();return;}g.setColor(new Color(83,176,247));int px=left,py=middle;for(int i=0;i<spectrum.length&&i*22050.0/(spectrum.length-1)<=8000;i++){int x=left+(int)((right-left)*(i*22050.0/(spectrum.length-1))/8000),y=top+(int)((middle-top)*Math.max(0,Math.min(1,-spectrum[i]/120)));g.drawLine(px,py,x,y);px=x;py=y;}
        int start=(column-count+240)%240;for(int i=0;i<count;i++){int source=(start+i)%240,x1=left+(right-left)*(240-count+i)/240,x2=left+(right-left)*(241-count+i)/240;g.drawImage(history,x1,middle+8,Math.max(x1+1,x2),bottom,source,0,source+1,128,null);}
        g.setColor(Ui.foreground());double span=count<2?0:(time[(column+239)%240]-time[start])/1e9;g.drawString(String.format(Locale.ROOT,"0—8 kHz | %.1f s snapshot history | dBFS/Hz",span),left,getHeight()-6);g.dispose();
    }
}
