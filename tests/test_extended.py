import csv,hashlib,json,subprocess,sys,unittest,uuid
from pathlib import Path
import numpy as np
import soundfile as sf
import torch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from model import ROOT,Extractor,RATE
from validate import read_audio
from experiment import canonical
from study import sisdr,snr,fit_component_metrics
from evaluate_annotations import evaluate

FIXTURES=ROOT/'.runtime/test-fixtures';FIXTURES.mkdir(parents=True,exist_ok=True)
class ExtendedTest(unittest.TestCase):
    def test_batching_and_copy_optimization_preserve_output_and_weights(self):
        x=np.random.default_rng(9).normal(0,.05,(1664*3+20,2)).astype(np.float32)
        reference=Extractor(threads=2,block_frames=416,legacy_copy=True).audio(x)
        for frames in (416,832,1664):
            m=Extractor(threads=2,block_frames=frames)
            before={k:hashlib.sha256(v.detach().numpy().tobytes()).digest() for k,v in m.model.state_dict().items()}
            actual=m.audio(x)
            self.assertEqual(actual.shape,x.shape)
            self.assertLess(float(np.max(np.abs(actual-reference))),1e-4)
            after={k:hashlib.sha256(v.detach().numpy().tobytes()).digest() for k,v in m.model.state_dict().items()}
            self.assertEqual(before,after)
    def test_short_tails_and_reset(self):
        m=Extractor(threads=2,block_frames=832)
        for length in (1,20,32,415,416,417,831,832,833):
            x=np.random.default_rng(length).normal(0,.02,(length,2)).astype(np.float32)
            a=m.audio(x);self.assertEqual(len(a),length);np.testing.assert_array_equal(a,m.audio(x))
    def test_rates_and_mono_stereo(self):
        for rate in (16000,22050,44100,48000,96000):
            for channels in (1,2):
                t=np.arange(rate//10)/rate;x=(.1*np.sin(2*np.pi*700*t)).astype(np.float32)
                data=x if channels==1 else np.stack([x,x*.5],1)
                path=FIXTURES/f'rate-{rate}-{channels}.wav';sf.write(path,data,rate,subtype='FLOAT')
                actual,original=read_audio(path);self.assertEqual(original,rate);self.assertLessEqual(abs(len(actual)-4410),1)
                stereo=canonical(actual);self.assertEqual(stereo.shape[1],2)
                if channels==1:np.testing.assert_array_equal(stereo[:,0],stereo[:,1])
    def test_sdr_reference_metrics_known_sources(self):
        rng=np.random.default_rng(5);target=rng.normal(0,.1,(20000,2)).astype(np.float32);noise=rng.normal(0,.1,target.shape).astype(np.float32)
        self.assertGreater(sisdr(target,target),100)
        self.assertLess(abs(snr(target+noise,target)),.2)
        fit=fit_component_metrics(target*.5+noise*.1,target,noise)
        self.assertAlmostEqual(fit['projected_target_gain_db'],-6.0206,places=3);self.assertAlmostEqual(fit['projected_added_background_suppression_db'],20,places=3)
    def test_human_annotations_exclude_unknown(self):
        path=FIXTURES/'annotations-unit.csv';path.write_text('target_present,target_audible_in_output\n1,1\n1,0\n0,1\n0,0\n,1\n')
        result=evaluate(path);self.assertEqual(result['counts'],dict(TP=1,FN=1,FP=1,TN=1));self.assertEqual(result['excluded'],1);self.assertEqual(result['false_positive_rate'],.5)
    def test_worker_rejects_nan_input(self):
        # 数字坏输入故障注入；不播放、不伪称为真实录音。
        import struct
        p=subprocess.Popen([sys.executable,str(ROOT/'backend/worker.py'),'--block','832'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        try:
            header=p.stdout.read(12);self.assertEqual(header,b'SH02'+struct.pack('>ii',832,44100))
            payload=struct.pack('>iq',1,7)+np.full((896,2),np.nan,np.float32).tobytes()
            stdout,stderr=p.communicate(payload,timeout=15);self.assertNotEqual(p.returncode,0);self.assertIn(b'ValueError',stderr);self.assertEqual(stdout,b'')
        finally:
            if p.poll() is None:p.kill();p.wait()
    def test_wait_policy_preserves_model_output(self):
        import os,struct
        windows=np.random.default_rng(71).normal(0,.025,(16,896,2)).astype(np.float32)
        all_outputs=[]
        for policy in ('0','200'):
            env=os.environ.copy();env['KMP_BLOCKTIME']=policy
            p=subprocess.Popen([sys.executable,str(ROOT/'backend/worker.py'),'--block','832'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env)
            try:
                self.assertEqual(p.stdout.read(12),b'SH02'+struct.pack('>ii',832,44100));output=[]
                for i,window in enumerate(windows):
                    p.stdin.write(struct.pack('>iq',1,i)+window.tobytes());p.stdin.flush()
                    header=p.stdout.read(32);self.assertEqual(len(header),32);self.assertEqual(struct.unpack('>qddd',header)[0],i)
                    audio=p.stdout.read(832*8);self.assertEqual(len(audio),832*8);output.append(np.frombuffer(audio,dtype='<f4').copy())
                p.stdin.write(struct.pack('>i',3));p.stdin.flush();p.communicate(timeout=15);self.assertEqual(p.returncode,0)
                all_outputs.append(np.stack(output))
            finally:
                if p.poll() is None:p.kill();p.wait()
        np.testing.assert_array_equal(all_outputs[0],all_outputs[1])
    def test_dataset_manifest_has_real_sources_and_hashes(self):
        path=ROOT/'samples/dataset/manifest.json'
        if not path.exists():self.skipTest('Run scripts/build_dataset.py to acquire licensed dataset')
        clips=json.loads(path.read_text(encoding='utf-8'))['clips']
        if any(not (ROOT/clip['file']).is_file() for clip in clips):self.skipTest('Licensed audio is local-only; run scripts/dataset.ps1 to acquire the dataset')
        for clip in clips:
            self.assertTrue(clip['source_url'].startswith('https://'));self.assertTrue(clip['license']);self.assertFalse(clip['clean_isolated_reference'])
            self.assertEqual(hashlib.sha256((ROOT/clip['file']).read_bytes()).hexdigest(),clip['sha256'])
if __name__=='__main__':unittest.main()
