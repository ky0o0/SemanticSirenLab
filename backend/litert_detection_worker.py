"""YD01-compatible optional same-HDF5 float CPU worker. No device APIs or TensorFlow import."""
import time as _startup_clock
_WORKER_START=_startup_clock.perf_counter()
import os
os.environ['CUDA_VISIBLE_DEVICES']='-1';os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
import struct,sys,time
import numpy as np,psutil
from scipy.signal import resample_poly
from litert_yamnet import FloatYamnet
from preprocessing import classifier_range
def read_exact(stream,n):
    data=bytearray(n);view=memoryview(data);offset=0
    while offset<n:
        count=stream.readinto(view[offset:])
        if not count:raise EOFError('Parent stream closed')
        offset+=count
    return data
def main():
    imports_done=_startup_clock.perf_counter()
    model=FloatYamnet()
    if 'tensorflow' in sys.modules:raise RuntimeError('Standalone worker must not import TensorFlow')
    process=psutil.Process();process.cpu_percent();source=sys.stdin.buffer;sink=sys.stdout.buffer
    from startup_metrics import write_startup_metrics
    write_startup_metrics(model,_WORKER_START,imports_done)
    sink.write(b'YD01'+struct.pack('>iiii',42998,44100,390,302));sink.flush()
    while True:
        command,=struct.unpack('>i',read_exact(source,4))
        if command==3:return
        if command!=1:raise ValueError('Invalid detection command')
        sequence,=struct.unpack('>q',read_exact(source,8));x=np.frombuffer(read_exact(source,42998*4),dtype='<f4')
        if not np.isfinite(x).all():raise ValueError('Nonfinite input')
        before=time.perf_counter();wave=resample_poly(x,160,441).astype(np.float32,copy=False)[:15600];wave,scale=classifier_range(wave);pre=(time.perf_counter()-before)*1000
        before=time.perf_counter();scores=model.scores(wave);ms=(time.perf_counter()-before)*1000
        sink.write(struct.pack('>qddddddd',sequence,ms,pre,scale,process.cpu_percent(),process.memory_info().rss,float(scores[390]),float(scores[302])));sink.flush()
if __name__=='__main__':
    try:main()
    except EOFError:pass
