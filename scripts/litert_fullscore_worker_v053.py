"""Study-only full521 CPU IPC. Production YD01 protocol remains unchanged."""
import os,sys,struct,time
from pathlib import Path
os.environ['CUDA_VISIBLE_DEVICES']='-1';os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
import numpy as np,psutil
from litert_yamnet import FloatYamnet
from litert_detection_worker import read_exact
def main():
    model=FloatYamnet();process=psutil.Process();source=sys.stdin.buffer;sink=sys.stdout.buffer
    if 'tensorflow' in sys.modules:raise RuntimeError('Isolated study worker imported TensorFlow')
    sink.write(b'FS53'+bytes.fromhex(model.provenance['model_sha256']));sink.flush()
    while True:
        command,=struct.unpack('>i',read_exact(source,4))
        if command==3:return
        if command!=1:raise ValueError('Unknown full-score study command')
        sequence,=struct.unpack('>q',read_exact(source,8));audio=np.frombuffer(read_exact(source,15600*4),dtype='<f4');before=time.perf_counter();scores=model.scores(audio);ms=(time.perf_counter()-before)*1000
        sink.write(struct.pack('>qdq',sequence,ms,process.memory_info().rss)+scores.astype('<f4',copy=False).tobytes());sink.flush()
if __name__=='__main__':
    try:main()
    except EOFError:pass
