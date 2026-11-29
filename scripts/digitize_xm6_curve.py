"""Read published plot pixels; never synthesize an XM6 curve or execute page code."""
import argparse, hashlib, json
from pathlib import Path
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]

def main():
    parser=argparse.ArgumentParser();parser.add_argument('image',type=Path);args=parser.parse_args()
    rgb=np.asarray(Image.open(args.image).convert('RGB')).astype(float)
    if rgb.shape[:2]!=(600,1200):raise ValueError('Expected reviewed 1200x600 LTT plot')
    # Visually checked logarithmic axis:20Hz at54px,20kHz at1174px;
    # 0dBr at231px,-60dBr at515px. The coloured title band is excluded.
    frequencies=[20,25,31.5,40,50,63,80,100,125,160,200,250,315,400,500,630,800,1000,1250,1600,2000,2500,3150,4000,5000,6300,8000,10000,12500,16000,20000]
    values=[]
    for f in frequencies:
        x=54+1120*np.log10(f/20)/3
        block=rgb[180:515,max(55,round(x)-2):min(1174,round(x)+3)]
        red=(block[:,:,0]>125)&(block[:,:,0]>block[:,:,1]*1.5)&(block[:,:,0]>block[:,:,2]*1.3)
        blue=(block[:,:,2]>115)&(block[:,:,2]>block[:,:,0]*1.35)&(block[:,:,1]>block[:,:,0]*1.15)
        item={'hz':f}
        for key,mask in [('anc_on_gain_db',red),('passive_gain_db',blue)]:
            yy,xx=np.where(mask)
            if not len(yy):raise ValueError('No trace pixels at '+str(f))
            item[key]=round((231-(180+float(np.median(yy))))/(284/60)*2)/2
        values.append(item)
    profile=dict(schema_version=1,id='xm6-ltt-2025-right-average',device='Sony WH-1000XM6',
        source_url='https://www.lttlabs.com/articles/2025/05/15/sounds-like-a-plan',
        image_url='https://storage.ghost.io/c/68/2d/682dc4d0-6daf-426a-b3d4-9f443976d0d8/content/images/2026/01/isolation-xm6.png',
        source_image_sha256=hashlib.sha256(args.image.read_bytes()).hexdigest(),
        method='31 log-frequency anchors digitized from reviewed plot, rounded0.5dB; signed amplitude gain, not uniform attenuation',
        conditions='LTT chart SC-SONYWH1000XM6-2025 version01; B&K5128; right cup; mean5reseats; pinknoise90dBA; ANC@MAX; plot under development',
        passive_definition='ANC OFF relative to no-headphone reference',
        anc_on_definition='Total ANC ON relative to same open reference; do not add passive loss again',
        approximate_pixel_read_error_db=0.7,error_scope='Axis/trace pixel reading only, not total measurement uncertainty or ear-to-ear fit variation',
        phase_measured=False,raw_measurements_available=False,physical_XM6_validated=False,
        interpolation='Linear dB on logHz; constant endpoint extrapolation below20Hz and above20kHz, unmeasured bands',
        rendering='Static linear-phase FIR, offline delay compensation; not real adaptive ANC',
        points=values)
    out=ROOT/'config/xm6-isolation.json';out.write_text(json.dumps(profile,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(points=len(values),passive_range=[min(v['passive_gain_db'] for v in values),max(v['passive_gain_db'] for v in values)],anc_range=[min(v['anc_on_gain_db'] for v in values),max(v['anc_on_gain_db'] for v in values)])))

if __name__=='__main__':main()
