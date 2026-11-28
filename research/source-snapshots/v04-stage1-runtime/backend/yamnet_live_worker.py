"""Asynchronous live-window adapter; official classifier, no audio output or recording."""
from yamnet_backend import Yamnet,read_exact
import struct,sys,time
import numpy as np
import psutil
from scipy.signal import resample_poly
from preprocessing import classifier_range

def main():
    model=Yamnet();process=psutil.Process();process.cpu_percent();source=sys.stdin.buffer;sink=sys.stdout.buffer
    sink.write(b'YL02'+struct.pack('>iii',42998,44100,198));sink.flush()
    while True:
        command,=struct.unpack('>i',read_exact(source,4))
        if command==3:return
        if command!=1:raise ValueError('Invalid live classifier command')
        sequence,=struct.unpack('>q',read_exact(source,8));audio=np.frombuffer(read_exact(source,42998*4),dtype='<f4')
        if not np.isfinite(audio).all():raise ValueError('Nonfinite live input')
        t=time.perf_counter();mono=resample_poly(audio,160,441).astype(np.float32)[:15600];mono,scale=classifier_range(mono);pre=(time.perf_counter()-t)*1000
        t=time.perf_counter();scores=model.scores(mono);ms=(time.perf_counter()-t)*1000
        sink.write(struct.pack('>qdddddddd',sequence,ms,pre,scale,process.cpu_percent(),process.memory_info().rss,float(scores[390]),float(scores[302]),float(scores[198])));sink.flush()
if __name__=='__main__':
    try:main()
    except EOFError:pass
