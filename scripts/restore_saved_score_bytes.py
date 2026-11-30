"""Restore only proven line-ending bytes of a saved numeric CSV; never infer scores."""
import argparse,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def digest(data):return hashlib.sha256(data).hexdigest()
def restore(data,proof):
    if digest(data)==proof['original_csv_sha256']:return data
    canonical=data.replace(b'\r\n',b'\n')
    if digest(canonical)!=proof['canonical_LF_sha256']:raise ValueError('Saved numeric CSV changed; refusing reconstruction')
    if 'line_endings' in proof:
        lines=canonical.splitlines();endings=proof['line_endings'];mapping={'LF':b'\n','CRLF':b'\r\n','NONE':b''}
        if len(lines)!=len(endings) or any(e not in mapping for e in endings):raise ValueError('Original newline pattern does not match saved CSV')
        original=b''.join(line+mapping[ending] for line,ending in zip(lines,endings))
    else:
        ending=proof['original_line_ending']
        if ending not in ['LF','CRLF']:raise ValueError('Unsupported original line-ending evidence')
        original=canonical.replace(b'\n',b'\r\n') if ending=='CRLF' else canonical
    if digest(original)!=proof['original_csv_sha256']:raise ValueError('Original byte SHA not reproduced; no score alteration allowed')
    return original
def main():
    p=argparse.ArgumentParser();p.add_argument('csv',type=Path);p.add_argument('proof',type=Path);p.add_argument('output',type=Path);a=p.parse_args();target=a.output.resolve()
    if not target.is_relative_to(ROOT/'.runtime'):raise ValueError('Reconstructed research cache must stay inside project.runtime')
    data=restore(a.csv.read_bytes(),json.loads(a.proof.read_text(encoding='utf-8')));target.parent.mkdir(parents=True,exist_ok=True)
    with target.open('xb') as f:f.write(data)
    print(json.dumps(dict(restored=True,sha256=digest(data),new_inference_calls=0,numeric_scores_changed=False)))
if __name__=='__main__':main()
