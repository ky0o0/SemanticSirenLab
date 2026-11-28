"""保存可复核的自动测试退出码、原始日志、代码/权重哈希和Java目标版本。"""
import hashlib,json,re,struct,subprocess,sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def source_snapshot():
    result={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()
            for sub in ('java/src/lab','backend','tests','scripts') for p in (ROOT/sub).glob('*') if p.suffix in ('.py','.java','.ps1')}
    for p in list((ROOT/'config').glob('*.json'))+list((ROOT/'vendor').glob('*manifest.json'))+[ROOT/'samples/dataset/manifest.json']:
        result[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
    for p in ROOT.iterdir():
        if p.is_file() and p.suffix in ('.cmd','.txt'):result[p.name]=hashlib.sha256(p.read_bytes()).hexdigest()
    return result

def main():
    folder=ROOT/'research/verification'/datetime.now().strftime('%Y%m%d-%H%M%S');folder.mkdir(parents=True,exist_ok=False)
    command=['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(ROOT/'scripts/test.ps1')]
    before=source_snapshot()
    run=subprocess.run(command,cwd=ROOT,capture_output=True,timeout=600)
    text=run.stdout.decode('utf-8',errors='replace')+'\nSTDERR:\n'+run.stderr.decode('utf-8',errors='replace')
    (folder/'test-log.txt').write_text(text,encoding='utf-8')
    code=source_snapshot();stable=before==code
    classfile=ROOT/'build/classes/lab/Main.class'
    result=dict(timestamp_utc=datetime.now(timezone.utc).isoformat(),command=command,exit_code=run.returncode,passed=run.returncode==0 and stable,source_unchanged_during_run=stable,source_before_sha256=before,
                python_unit_tests=[int(n) for n in re.findall(r'Ran (\d+) tests',text)],source_sha256=code,
                checkpoint_sha256=hashlib.sha256((ROOT/'vendor/SemanticHearing/experiments/dc_waveformer/39.pt').read_bytes()).hexdigest(),
                java_class_major=struct.unpack('>H',classfile.read_bytes()[6:8])[0] if classfile.exists() else None,
                physical_audio_devices_tested=False,acoustic_e2e_verified=False)
    (folder/'results.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(text);print('VERIFICATION_DIR='+str(folder));raise SystemExit(run.returncode if run.returncode else (0 if stable else 1))
if __name__=='__main__':main()
