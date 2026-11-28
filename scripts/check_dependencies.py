"""Read-only exact distribution checks for the selected project environment."""
import argparse,importlib.metadata as metadata
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser();p.add_argument('--aux',action='store_true');a=p.parse_args()
    paths=['requirements-yamnet-lock.txt'] if a.aux else ['requirements-inference.txt','requirements-research.txt'];fail=[];count=0
    for name in paths:
        for line in (ROOT/name).read_text(encoding='utf-8-sig').splitlines():
            if not line.strip() or line.startswith('#'):continue
            package,expected=line.strip().split('==',1)
            try:actual=metadata.version(package)
            except metadata.PackageNotFoundError:actual='missing'
            count+=1
            if actual!=expected:fail.append(package+': expected '+expected+', got '+actual)
    if not a.aux and metadata.version('torch')!='1.13.1+cpu':fail.append('Expected official pinned CPU torch 1.13.1+cpu')
    if fail:raise SystemExit('Dependency check failed: '+'; '.join(fail))
    print('Exact dependency versions PASS:',count,'auxiliary' if a.aux else 'core/research')
if __name__=='__main__':main()
