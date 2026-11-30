"""Local negative fixtures for public uploads; never authenticates or pushes."""
import importlib.util,json,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1];spec=importlib.util.spec_from_file_location('release_check',root/'scripts/release_check.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
checks=[]
for suffix in ['.pt','.safetensors','.h5','.tflite','.bin','.npy','.mp3']:
 assert m.inspect('example'+suffix,b'not a real model or audio');checks.append('deny'+suffix)
for value in [b'hf_'+b'x'*32,b'ghp_'+b'x'*32]:assert m.inspect('example.txt',value);checks.append('deny credential fixture')
home=b'C:'+bytes([92])+b'Users'+bytes([92])+b'KyoJo'+bytes([92])+b'private.txt';assert m.inspect('error.json',home);checks.append('deny raw local account path')
policy=json.loads((root/'config/publication-policy.json').read_text(encoding='utf8'));names=['PUBLICATION.md',*policy['required_license_files']];assert not m.publication_issues(policy,names);checks.append('approved exact destination / exclusions / licenses')
for changed in [{'repository':'someone/else'},{'distribute_model_weights':True},{'required_license_files':[]}]:
 p={**policy,**changed};assert m.publication_issues(p,names);checks.append('deny weakened policy')
assert m.publication_issues(policy,names+['hidden-assets.zip']);checks.append('deny opaque public archive')
assert not m.inspect('research/data/example.csv',b'time,value\n0,1\n');checks.append('allow ordinary numeric data')
out=Path(sys.argv[1]);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps({'passed':True,'checks':checks,'network_requests':0,'uploads':0},indent=2)+'\n',encoding='utf8');print('PASS',len(checks),'public upload guard checks')
