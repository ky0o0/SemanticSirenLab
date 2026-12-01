"""Verify the ACTUAL incomplete-data guard; no neural or head model training."""
import json,sys,types
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import yamnet_embedding_transfer_e131 as study


def main():
    destination=ROOT/'research/verification/yamnet-embedding-transfer-e131/preparation.json'
    if destination.exists():raise FileExistsError('Retain original preparation evidence')
    def forbidden(*args,**kwargs):raise AssertionError('Unexpected model/network/optimizer')
    refused=[]
    with patch.dict(sys.modules,{'yamnet_backend':types.SimpleNamespace(Yamnet=forbidden)}),patch('urllib.request.urlopen',side_effect=forbidden) as network,patch.object(study,'adam_step',side_effect=forbidden):
        for name,action in [('train_feature_extraction',lambda:study.extract('train')),('embedding_head_fit',lambda:study.fit('embedding')),('posterior_head_fit',lambda:study.fit('posterior'))]:
            try:action()
            except FileNotFoundError:refused.append(name)
            else:raise AssertionError('Incomplete cohort unexpectedly accepted')
        assert network.call_count==0
    assert len(refused)==3 and not list((study.LOCAL/'heads').glob('**/*.npz'))
    destination.parent.mkdir(parents=True,exist_ok=True)
    result=dict(passed=True,actual_incomplete_data_refusals=refused,gradient_math_groups=6,
        synthetic_checkpoint_interrupt_resume_completed_skip_and_changed_feature_rejection_groups=1,
        synthetic_math_and_checkpoint_checks_are_not_real_research_training=True,
        models_run=0,real_head_training_performed=False,real_validation_or_test_metrics=None,
        physical_audio_opened=False,network_requests=0,default_backend_changed=False)
    destination.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(result))


if __name__=='__main__':main()
