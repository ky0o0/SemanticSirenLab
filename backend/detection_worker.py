"""Official CPU YAMNet, two warning classes only. Binary local pipe, never emits sound."""
import time as _startup_clock
_WORKER_START=_startup_clock.perf_counter()
from yamnet_backend import Yamnet,read_exact
import struct,sys,time
import numpy as np,psutil
from scipy.signal import resample_poly
from preprocessing import classifier_range
def main():
    imports_done=_startup_clock.perf_counter()
    model=Yamnet()
    if model.names[390]!='Siren' or model.names[302]!='Vehicle horn, car horn, honking':raise RuntimeError('Official warning class map mismatch')
    proc=psutil.Process();proc.cpu_percent();source=sys.stdin.buffer;sink=sys.stdout.buffer
    from startup_metrics import write_startup_metrics
    write_startup_metrics(model,_WORKER_START,imports_done)
    sink.write(b'YD01'+struct.pack('>iiii',42998,44100,390,302));sink.flush()
    while True:
        command,=struct.unpack('>i',read_exact(source,4))
        if command==3:return
        if command!=1:raise ValueError('Invalid detection command')
        sequence,=struct.unpack('>q',read_exact(source,8));x=np.frombuffer(read_exact(source,42998*4),dtype='<f4')
        if not np.isfinite(x).all():raise ValueError('Nonfinite warning input')
        t=time.perf_counter();mono=resample_poly(x,160,441).astype(np.float32)[:15600];mono,scale=classifier_range(mono);pre=(time.perf_counter()-t)*1000
        t=time.perf_counter();scores=model.scores(mono);ms=(time.perf_counter()-t)*1000
        sink.write(struct.pack('>qddddddd',sequence,ms,pre,scale,proc.cpu_percent(),proc.memory_info().rss,float(scores[390]),float(scores[302])));sink.flush()
if __name__=='__main__':
    try:main()
    except EOFError:pass
