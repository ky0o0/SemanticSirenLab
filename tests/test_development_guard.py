import json,subprocess,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from development_guard import operate

class DevelopmentGuardTest(unittest.TestCase):
    def test_ownership_expiry_and_release(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            with patch('development_guard.active_jobs',return_value=[]),patch('development_guard.time.time',return_value=1000):
                first=operate(root,'acquire','a',ttl=60);self.assertTrue(first['ok'])
                self.assertFalse(operate(root,'acquire','b')['ok'])
                self.assertFalse(operate(root,'release',token='wrong')['ok'])
                self.assertTrue(operate(root,'assert',token=first['token'])['ok'])
            with patch('development_guard.active_jobs',return_value=[]),patch('development_guard.time.time',return_value=1061):
                second=operate(root,'acquire','b');self.assertTrue(second['ok'])
                self.assertFalse(operate(root,'renew',token=first['token'])['ok'])
                self.assertTrue(operate(root,'release',token=second['token'])['ok'])
    def test_running_job_blocks_expired_lease_recovery(self):
        with tempfile.TemporaryDirectory() as d,patch('development_guard.active_jobs',return_value=[dict(pid=123,name='java.exe')]):
            result=operate(Path(d),'acquire','b');self.assertFalse(result['ok']);self.assertIn('process_running',result['reason'])
    def test_two_processes_cannot_both_acquire(self):
        with tempfile.TemporaryDirectory() as d:
            script=Path(__file__).resolve().parents[1]/'scripts/development_guard.py'
            children=[subprocess.Popen([sys.executable,str(script),'acquire','--owner',name,'--root',d],stdout=subprocess.PIPE,stderr=subprocess.PIPE) for name in ('a','b')]
            results=[p.communicate(timeout=10) for p in children]
            self.assertEqual(sum(p.returncode==0 for p in children),1)
            self.assertTrue(all(p.returncode in (0,2) for p in children),results)

if __name__=='__main__':unittest.main()
