"""Boundary tests for real detector imports, no AI training or audio device use."""
import importlib.util,json,subprocess,sys,tempfile,unittest
from pathlib import Path
import numpy as np,soundfile as sf
ROOT=Path(__file__).resolve().parents[1]
class DetectionPrepareTest(unittest.TestCase):
    def prepare(self,source,out):
        return subprocess.run([sys.executable,'-X','utf8',str(ROOT/'backend/detect_prepare.py'),str(source),str(out)],capture_output=True,text=True,timeout=10)
    def test_mono_samplerates_and_linear_resample(self):
        with tempfile.TemporaryDirectory()as d:
            for rate in (16000,44100,48000):
                source=Path(d)/f'{rate}.wav';out=Path(d)/f'{rate}-out.wav';x=np.sin(2*np.pi*440*np.arange(rate//10)/rate).astype(np.float32)*.1;sf.write(source,x,rate)
                result=self.prepare(source,out);self.assertEqual(result.returncode,0,result.stderr);y,r=sf.read(out,always_2d=True);self.assertEqual(r,44100);self.assertEqual(y.shape,(4410,2));np.testing.assert_array_equal(y[:,0],y[:,1]);self.assertGreater(float(np.std(y)),.05)
    def test_preserves_existing_file_and_rejects_extra_channels(self):
        with tempfile.TemporaryDirectory()as d:
            source=Path(d)/'input.wav';out=Path(d)/'output.wav';sf.write(source,np.zeros((480,3)),48000);self.assertNotEqual(self.prepare(source,out).returncode,0);self.assertFalse(out.exists())
            sf.write(source,np.zeros(480),48000);out.write_bytes(b'keep');self.assertNotEqual(self.prepare(source,out).returncode,0);self.assertEqual(out.read_bytes(),b'keep')
    def test_nan_float_audio_rejected(self):
        with tempfile.TemporaryDirectory()as d:
            source=Path(d)/'nan.wav';out=Path(d)/'out.wav';sf.write(source,np.full(480,np.nan),48000,subtype='FLOAT');self.assertNotEqual(self.prepare(source,out).returncode,0);self.assertFalse(out.exists())
if __name__=='__main__':unittest.main()
