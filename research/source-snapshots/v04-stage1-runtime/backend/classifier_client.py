"""Bounded binary client for one persistent, isolated official YAMNet process."""
import math,struct,subprocess,threading
from pathlib import Path
import numpy as np
import psutil
from scipy.signal import resample_poly
from preprocessing import classifier_range
ROOT=Path(__file__).resolve().parents[1]

class ClassifierClient:
    def __init__(self):
        self.process=subprocess.Popen([str(ROOT/'.venv-yamnet/Scripts/python.exe'),'-X','utf8','-u',str(ROOT/'backend/yamnet_backend.py'),'--worker'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        self.sequence=0;self.stderr=bytearray()
        def drain():
            while True:
                part=self.process.stderr.read(1024)
                if not part:return
                self.stderr.extend(part)
                if len(self.stderr)>20000:del self.stderr[:-20000]
        self.drain=threading.Thread(target=drain,daemon=True);self.drain.start()
        timer=threading.Timer(60,self.kill);timer.daemon=True;timer.start()
        try:
            if self.read(16)!=b'YB01'+struct.pack('>iii',15600,16000,198):raise RuntimeError('Classifier handshake mismatch')
        except BaseException:
            self.kill()
            try:self.process.wait(timeout=3)
            except subprocess.TimeoutExpired:pass
            for stream in (self.process.stdin,self.process.stdout,self.process.stderr):stream.close()
            raise
        finally:timer.cancel()
    def read(self,length):
        parts=bytearray()
        while len(parts)<length:
            value=self.process.stdout.read(length-len(parts))
            if not value:raise RuntimeError('Classifier stopped: '+bytes(self.stderr[-1500:]).decode('utf-8',errors='replace'))
            parts.extend(value)
        return parts
    def kill(self):
        try:
            parent=psutil.Process(self.process.pid)
            for child in parent.children(recursive=True):
                try:child.kill()
                except psutil.Error:pass
            parent.kill()
        except psutil.Error:pass
    def score(self,window):
        if window.shape!=(15600,) or not np.isfinite(window).all():raise ValueError('Invalid classifier window')
        timer=threading.Timer(5,self.kill);timer.daemon=True;timer.start();sequence=self.sequence;self.sequence+=1
        try:
            self.process.stdin.write(struct.pack('>iq',1,sequence));self.process.stdin.write(window.astype('<f4',copy=False).tobytes());self.process.stdin.flush()
            result=struct.unpack('>qdddddd',self.read(56))
            if result[0]!=sequence or not np.isfinite(result[1:]).all():raise RuntimeError('Classifier sequence or numeric output invalid')
            return dict(model_ms=result[1],cpu_one_core_pct=result[2],rss_bytes=result[3],siren_score=result[4],car_horn_score=result[5],bicycle_bell_score=result[6])
        finally:timer.cancel()
    def audio(self,audio,rate=44100):
        mono=audio.mean(axis=1) if audio.ndim==2 else audio;g=math.gcd(rate,16000)
        mono=resample_poly(mono,16000//g,rate//g).astype(np.float32) if rate!=16000 else mono.astype(np.float32,copy=False)
        if not len(mono):raise ValueError('Empty classifier audio')
        if not np.isfinite(mono).all():raise ValueError('Nonfinite classifier audio')
        # Bandlimited resampling can overshoot valid PCM peaks. Preserve its shape with
        # one clip-wide gain, never clip samples or silently treat a score as probability.
        mono,scale=classifier_range(mono)
        rows=[];starts=list(range(0,max(1,len(mono)-15600+1),7680))
        for start in starts:
            valid=min(15600,len(mono)-start);window=np.zeros(15600,np.float32);window[:valid]=mono[start:start+valid]
            rows.append(dict(input_start_seconds=start/16000,decision_context_end_seconds=(start+15600)/16000,zero_padded_samples=15600-valid,resample_common_scale=scale,**self.score(window)))
        return rows
    def close(self):
        try:self.process.stdin.write(struct.pack('>i',3));self.process.stdin.flush();self.process.wait(timeout=3)
        except Exception:self.kill()
        finally:
            for stream in (self.process.stdin,self.process.stdout,self.process.stderr):
                try:stream.close()
                except Exception:pass
    def __enter__(self):return self
    def __exit__(self,*args):self.close()
