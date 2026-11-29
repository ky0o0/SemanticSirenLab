"""Decode a user-selected file privately; no recording, playback or upload."""
import argparse,json,math
from pathlib import Path
import numpy as np,soundfile as sf
from scipy.signal import resample_poly
def main():
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    if a.output.exists():raise FileExistsError('Preserve earlier imported file')
    info=sf.info(a.input)
    if info.channels not in (1,2) or not 0<info.duration<=600:raise ValueError('Choose mono/stereo audio of at most 10 minutes')
    x,rate=sf.read(a.input,dtype='float32',always_2d=True)
    if not np.isfinite(x).all():raise ValueError('Nonfinite audio')
    if rate!=44100:
        g=math.gcd(rate,44100);x=resample_poly(x,44100//g,rate//g).astype(np.float32)
    if x.shape[1]==1:x=np.repeat(x,2,axis=1)
    scale=min(1,.98/max(float(np.abs(x).max()),1e-12));x*=scale;a.output.parent.mkdir(parents=True,exist_ok=True);sf.write(a.output,x,44100,subtype='PCM_16')
    print(json.dumps(dict(ready=True,source_rate=rate,source_channels=info.channels,seconds=len(x)/44100,common_scale=scale)))
if __name__=='__main__':main()
