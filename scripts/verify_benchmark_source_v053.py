"""Reconstruct historical Java source plus measured overlay; compare every class to actual JAR."""
import argparse,hashlib,io,json,subprocess,tarfile,tempfile,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(data):return hashlib.sha256(data).hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--base-ref',default='efa5ae66f594ddac5926dd864811673cfc012ff1');a=p.parse_args();run=a.run.resolve()
    if not run.is_relative_to((ROOT/'experiments').resolve()):raise ValueError('Only project experiment source proofs')
    provenance=json.loads((run/'provenance.json').read_text(encoding='utf-8'));jar=run/'measured.jar'
    if sha(jar.read_bytes())!=provenance['build/SemanticSirenLab.jar']:raise RuntimeError('Actual JAR changed')
    for name,digest in provenance.items():
        if name.startswith('build/'):continue
        if sha((run/'source-snapshot'/name).read_bytes())!=digest:raise RuntimeError('Measured overlay changed')
    folder=Path(tempfile.mkdtemp(prefix='reconstruct-v053-',dir=ROOT/'.runtime/development'));archive=subprocess.run(['git','-C',str(ROOT),'archive',a.base_ref,'java'],check=True,capture_output=True).stdout
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        for member in tar:
            if not member.isfile() or not member.name.startswith('java/src/lab/') or not member.name.endswith('.java'):continue
            target=(folder/member.name).resolve()
            if not target.is_relative_to(folder.resolve()):raise ValueError('Source archive path escaped')
            target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(tar.extractfile(member).read())
    for source in (run/'source-snapshot/java').rglob('*.java'):
        target=folder/'java'/source.relative_to(run/'source-snapshot/java');target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(source.read_bytes())
    jdk=ROOT/'.runtime/jdk25/jdk-25.0.5.1+2';classes=folder/'classes';classes.mkdir()
    sources=sorted((folder/'java/src/lab').glob('*.java'));subprocess.run([str(jdk/'bin/javac.exe'),'--release','17','-encoding','UTF-8','-d',str(classes),*[str(p) for p in sources]],check=True,capture_output=True,timeout=60)
    with zipfile.ZipFile(jar) as z:expected={n:sha(z.read(n)) for n in z.namelist() if n.endswith('.class')}
    actual={p.relative_to(classes).as_posix():sha(p.read_bytes()) for p in classes.rglob('*.class')}
    mismatches=[n for n in sorted(set(actual)|set(expected)) if actual.get(n)!=expected.get(n)]
    result={'passed':not mismatches,'measured_jar_sha256':sha(jar.read_bytes()),'base_source_commit':a.base_ref,'overlay_source_sha256':provenance,'java_source_files':len(sources),'class_files':len(expected),'classes_differing':mismatches,'method':'All class bytes reconstructed with project JDK25.0.5.1 --release17; JAR timestamps/manifest not used as an equality proxy','physical_audio_opened':False,'ai_model_loaded':False}
    (run/'complete-java-source-proof.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps({k:v for k,v in result.items() if k!='overlay_source_sha256'}));raise SystemExit(0 if result['passed'] else 1)
if __name__=='__main__':main()
