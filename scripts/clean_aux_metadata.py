"""Quarantine stale duplicate dist-info only when the pinned version is also installed."""
import argparse,importlib.metadata as metadata,json,re,shutil,time,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def clean(project):
    project=project.resolve();site=(project/'.venv-yamnet/Lib/site-packages').resolve();archive=(project/'.runtime/aux-stale-metadata').resolve()
    if not (project/'vendor/yamnet-manifest.json').is_file() or not site.is_relative_to(project) or not archive.is_relative_to(project):raise ValueError('Expected project-local auxiliary environment')
    normalize=lambda name:re.sub(r'[-_.]+','-',name).lower()
    expected={normalize(line.split('==')[0]):line.split('==')[1] for line in (project/'requirements-yamnet-lock.txt').read_text(encoding='utf-8-sig').splitlines() if line.strip() and not line.startswith('#')}
    groups={}
    for dist in metadata.distributions(path=[str(site)]):groups.setdefault(normalize(dist.metadata['Name']),[]).append(dist)
    moved=[]
    for name,distributions in groups.items():
        wanted=expected.get(name)
        if wanted is None or not any(d.version==wanted for d in distributions):continue
        for d in distributions:
            if d.version==wanted:continue
            source=Path(d._path).resolve();target=(archive/(source.name+'-'+uuid.uuid4().hex[:8])).resolve()
            if source.parent!=site or not source.name.lower().endswith('.dist-info') or not target.is_relative_to(archive):raise ValueError('Metadata path outside scoped environment')
            stale=d.version;archive.mkdir(parents=True,exist_ok=True);shutil.move(str(source),str(target));moved.append(dict(package=name,stale_version=stale,pinned_version=wanted,quarantine=target.relative_to(project).as_posix()))
    return dict(moved=moved,package_code_removed=False,scope='Only duplicate metadata with a present pinned version; no model, environment or global package deletion')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--project',type=Path,default=ROOT);a=p.parse_args();print(json.dumps(clean(a.project)))
