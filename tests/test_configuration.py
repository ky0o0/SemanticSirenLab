import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from experiment_config import validate,PROFILES

class ConfigurationTest(unittest.TestCase):
    def base(self):return dict(schema_version=1,input_file='public.wav',targets=['siren'])
    def test_valid_profiles_and_retired_module(self):
        for profile in PROFILES:validate(self.base()|dict(profile=profile))
        validate(self.base()|dict(startup_history_seconds=2))
        for history in (True,1,-2,float('nan')):
            with self.assertRaises(ValueError):validate(self.base()|dict(startup_history_seconds=history))
        with self.assertRaises(ValueError):validate(self.base()|dict(targets=[],bell=True))
        with self.assertRaises(ValueError):validate(self.base()|dict(bell=True))
        self.assertEqual(PROFILES['balanced'],(2,832))
    def test_unsupported_target_is_not_silently_mapped(self):
        for targets in (['bicycle_bell'],['siren','siren'],['unknown'],[]):
            with self.assertRaises(ValueError):validate(self.base()|dict(targets=targets))
    def test_resource_and_nonfinite_bounds(self):
        for key,value in [('repeats',0),('repeats',21),('repeats',True),('source_rate',8000),('channel_mode','binaural'),('input_gain',float('nan')),('snr_db',float('inf')),('snr_db',True),('seed',-1),('seed',1.5),('bell','yes')]:
            with self.subTest(key=key,value=value),self.assertRaises(ValueError):validate(self.base()|{key:value})
    def test_empty_or_nonstring_paths_rejected(self):
        for extra in ({'input_file':''},{'input_file':0},{'background_file':25}):
            with self.assertRaises(ValueError):validate(self.base()|extra)
if __name__=='__main__':unittest.main()
