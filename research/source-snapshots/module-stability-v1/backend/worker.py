"""专用子进程 stdin/stdout 二进制 IPC；音频不经过网络或磁盘。"""
import argparse
import os
import struct
import sys
import time
import numpy as np
import psutil
import torch
from model import ExtractionBank,labels


def read_exact(stream, n):
    result = bytearray()
    while len(result) < n:
        part = stream.read(n-len(result))
        if not part:
            raise EOFError("Parent pipe closed")
        result.extend(part)
    return result


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--threads", type=int, default=2)
    p.add_argument("--block", type=int, default=416)
    p.add_argument('--targets',default='siren')
    p.add_argument('--strategy',choices=['joint','independent'],default='joint')
    args = p.parse_args()
    # Java默认传入0；单独启动worker也采用实测的低空转配置，尊重显式环境覆盖。
    os.environ.setdefault('KMP_BLOCKTIME','0')
    torch.set_num_interop_threads(1)
    model = ExtractionBank(args.targets,args.strategy,threads=args.threads,block_frames=args.block)
    model.step(np.zeros((args.block+64, 2), np.float32))
    model.reset()
    proc = psutil.Process()
    cpu_origin, wall_origin = time.process_time(), time.perf_counter()
    cpu_pct, rss = 0.0, proc.memory_info().rss
    input_bytes=bytearray((args.block+64)*2*4)
    view=memoryview(input_bytes)
    x=np.frombuffer(input_bytes,dtype='<f4').reshape(args.block+64,2)
    source, sink = sys.stdin.buffer, sys.stdout.buffer
    sink.write(b"SH02"+struct.pack('>ii',args.block,44100))
    sink.flush()
    while True:
        command, = struct.unpack(">i", read_exact(source,4))
        if command == 3:
            break
        if command == 2:
            model.reset()
            continue
        if command==4:
            mask,=struct.unpack('>i',read_exact(source,4))
            if mask<=0 or mask>=(1<<len(labels())):raise ValueError('Invalid target mask')
            model.set_targets([name for i,name in enumerate(labels()) if mask&(1<<i)])
            continue
        if command==6:
            strategy,=struct.unpack('>i',read_exact(source,4))
            if strategy not in (0,1):raise ValueError('Invalid extraction strategy')
            model.strategy='independent' if strategy else 'joint';model.set_targets(model.targets)
            continue
        if command not in (1,5):
            raise ValueError("Invalid IPC command")
        sequence,=struct.unpack('>q',read_exact(source,8))
        filled=0
        while filled<len(view):
            count=source.readinto(view[filled:])
            if not count: raise EOFError('Incomplete audio frame')
            filled+=count
        start = time.perf_counter()
        y = model.step(x)
        model_ms = (time.perf_counter()-start)*1000
        now=time.perf_counter()
        if now-wall_origin>=.5:
            current_cpu=time.process_time()
            cpu_pct=(current_cpu-cpu_origin)/(now-wall_origin)*100
            cpu_origin,wall_origin=current_cpu,now
            rss=proc.memory_info().rss
        sink.write(struct.pack(">qddd",sequence,model_ms,cpu_pct,rss))
        if command==5:
            mask=sum(1<<labels().index(name) for name in model.stems)
            sink.write(struct.pack('>i',mask))
        sink.write(y.tobytes(order='C'))
        if command==5:
            for name in labels():
                if name in model.stems:sink.write(model.stems[name].tobytes(order='C'))
        sink.flush()


if __name__ == "__main__":
    try:
        main()
    except EOFError:
        pass
