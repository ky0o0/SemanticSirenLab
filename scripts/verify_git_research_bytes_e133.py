"""Selected Git-export byte migration probe, not model or hardware acceptance.

Use the actual frozen E131 guard and E130 fingerprints against thirteen public
source/protocol inputs. No audio, weights, venv or request history is exported.
"""
import argparse,hashlib,json,subprocess,sys,time
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import us8k_transfer_data_e130 as data
import yamnet_embedding_transfer_e131 as head


def read(path):return json.loads(path.read_text(encoding='utf-8'))
def sha(raw):return hashlib.sha256(raw).hexdigest()


def probe(ref,output):
    if output.exists():raise FileExistsError('Retain every Git-export observation')
    protocols=['research/protocols/us8k-transfer-data-e130-r1.json','research/protocols/us8k-transfer-data-e130-r2.json','research/protocols/yamnet-embedding-transfer-e131.json']
    dp=read(ROOT/protocols[1]);hp=read(ROOT/protocols[2]);names=set(protocols)
    for method in (dp,hp):names.update(k.split('#')[0] for k in method['hashes'])
    sandbox=ROOT/'.runtime'/('git-byte-e133-'+str(time.time_ns()));sandbox.mkdir(parents=True)
    exported={};raw_differences=[]
    for name in sorted(names):
        if name.startswith('/') or '..' in Path(name).parts:raise ValueError('Unsafe pinned input')
        spec=':'+name if ref=='index' else ref+':'+name
        raw=subprocess.check_output(['git','show',spec],cwd=ROOT);exported[name]=raw
        target=sandbox/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
        current=(ROOT/name).read_bytes()
        if current!=raw:raw_differences.append(dict(path=name,current_sha256=sha(current),git_sha256=sha(raw),only_line_endings=current.replace(b'\r\n',b'\n')==raw.replace(b'\r\n',b'\n')))
    with patch.object(data,'ROOT',sandbox):
        actual_data=data.fingerprints();data_match=actual_data==dp['hashes']
    with patch.object(head,'ROOT',sandbox),patch.object(head,'PROTOCOL',sandbox/protocols[2]):
        actual_head=head.fingerprints();head_mismatch=[k for k,v in hp['hashes'].items() if actual_head.get(k)!=v]
        try:head.protocol();head_guard=True
        except ValueError:head_guard=False
    current_backend=(ROOT/'backend/yamnet_backend.py').read_bytes()
    result=dict(reference=ref,git_head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        selected_public_inputs=len(names),raw_byte_differences=raw_differences,
        e130_fingerprints_match=data_match,e131_fingerprint_mismatch_keys=head_mismatch,e131_actual_protocol_guard_passes=head_guard,
        expected_backend_sha256=hp['hashes']['backend/yamnet_backend.py'],working_backend_sha256=sha(current_backend),
        git_backend_sha256=sha(exported['backend/yamnet_backend.py']),working_backend_still_matches_original_pin=sha(current_backend)==hp['hashes']['backend/yamnet_backend.py'],
        vendor_manifest_canonical_json_matches=actual_head['vendor/yamnet-manifest.json#canonical-json']==hp['hashes']['vendor/yamnet-manifest.json#canonical-json'],
        sandbox_relative=sandbox.relative_to(ROOT).as_posix(),new_AI_calls=0,network_requests=0,private_runtime_or_model_exported=False,
        physical_audio_opened=False,scope='Only pinned source/protocol Git export; no full App/ThinkPad/environment/model/data migration acceptance')
    output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(result))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--ref',choices=['HEAD','index'],required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();probe(a.ref,a.output)
