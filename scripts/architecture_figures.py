"""Original simplified architecture diagrams; no copyrighted paper figures copied."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'research/figures'
def draw(name,title,boxes,arrows,note):
    fig,ax=plt.subplots(figsize=(12,6));ax.set(xlim=(0,12),ylim=(0,6));ax.axis('off')
    for key,(x,y,w,h,text,color) in boxes.items():
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=.12',facecolor=color,edgecolor='#66829b'));ax.text(x+w/2,y+h/2,text,ha='center',va='center',fontsize=10)
    for a,b,label in arrows:
        x,y,w,h,*_=boxes[a];u,v,m,n,*_=boxes[b];start=(x+w,y+h/2);end=(u,v+n/2)
        if abs(u-x)<.1:
            start=(x+w/2,y+h if v>y else y);end=(u+m/2,v if v>y else v+n)
        ax.annotate('',xy=end,xytext=start,arrowprops=dict(arrowstyle='->',color='#365e7c',lw=1.8));ax.text((start[0]+end[0])/2,(start[1]+end[1])/2+.14,label,ha='center',fontsize=8)
    fig.suptitle(title,fontsize=14);fig.text(.04,.03,note,fontsize=9);fig.tight_layout(rect=(0,.06,1,.94));OUT.mkdir(parents=True,exist_ok=True);fig.savefig(OUT/(name+'.png'),dpi=180);fig.savefig(OUT/(name+'.svg'));plt.close(fig)
def main():
    blue='#e6f0fc';green='#e3f5ef';yellow='#fff3d6'
    draw('software-principle','Controlled indoor prototype: extraction and recognition are different',{
      'input':(.2,3.8,2.2,1,'Licensed file /\nexplicit microphone',blue),'pcm':(3,3.8,1.7,1,'44.1 kHz\n2-channel PCM',blue),'extract':(5.4,3.8,2.4,1,'Official 39.pt\nSiren / car horn',green),'output':(8.7,3.8,2.7,1,'Mute default\nGain + peak limiter\nExplicit playback only',green),
      'bell':(5.4,1.1,2.4,1.2,'YAMNet classifier\n16 kHz mono\n975 ms context',yellow),'score':(8.7,1.1,2.7,1.2,'Raw class scores\nNO separated bell audio\nNO alert sound',yellow)},
      [('input','pcm',''),('pcm','extract',''),('extract','output','waveform'),('pcm','bell','resample / window'),('bell','score','classification')],
      'Headphone ANC operates independently. No road-safety guarantee. Acoustic end-to-end latency remains unmeasured.')
    draw('system-architecture','SemanticSirenLab architecture and measured data paths',{
      'ui':(.2,3.9,2.3,1.1,'Java17 Swing UI\nLive / Test / Results\nExperiment',blue),'engine':(3.2,3.9,2,1.1,'AudioEngine\nbounded resources\nProcessTask',blue),'python':(6,3.9,2.3,1.1,'Python subprocess\nPyTorch CPU 39.pt\nOptional TF CPU',green),'store':(9.2,3.9,2.3,1.1,'Waveforms\nMeasured CSV / JSON\nLocal logs',green),
      'protocol':(3.2,1.2,2,1.1,'SH02 extraction\nYL01 classification\nSequence + watchdog',yellow),'batch':(6,1.2,2.3,1.1,'Validated JSON\nSources + hashes\nBatch experiments',yellow),'research':(9.2,1.2,2.3,1.1,'Sanitized exports\nResearch tables/plots\nPrivate Git backup',yellow)},
      [('ui','engine','actions / snapshots'),('engine','python','binary IPC'),('python','store','actual measurements'),('engine','protocol',''),('protocol','batch','file mode'),('batch','research','provenance gates'),('store','research','redaction')],
      'Live microphone audio is not saved or uploaded. Models and Python environments are excluded from source/Git delivery.')
    draw('official-model-flow','Simplified official Semantic Hearing signal flow (unchanged network)',{
      'wave':(.2,3.8,1.8,1,'Two-channel\nwaveform',blue),'encode':(2.6,3.8,2,1,'Shared convolution\nencoder',blue),'mask':(5.2,3.8,2.4,1,'Conditional mask\ncausal DCC +\nTransformer decoder',green),'decode':(8.4,3.8,2.7,1,'Mask latent features\nTransposed convolution\nTwo-channel output',green),
      'label':(2.6,1.1,2,1,'20-D official\nclass vector',yellow),'state':(5.2,1.1,2.4,1,'Streaming buffers\ncontinuously carried\nseparate per stream',yellow)},
      [('wave','encode',''),('encode','mask','latent features'),('mask','decode',''),('label','mask','class embedding'),('state','mask','history')],
      'Based on Semantic Hearing paper pp.5-6, section 3.2 and fixed official Net/MaskNet code. Diagram is an original simplification.')
    print('Architecture SVG/PNG diagrams generated')
if __name__=='__main__':main()
