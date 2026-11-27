"""备份用非敏感CSV/JSON副本；原始实验文件留在本地不改动。"""
import csv,hashlib,json,re,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/data'
ALLOWED_NAMES={'summary.json','validation.json','reference_metrics.json','comparison.json','study.json','suite-status.json','configuration.json','telemetry-cost.json','quality-assessment.json'}
def redact_text(text):
    for base in (str(ROOT),str(ROOT).replace('\\','/')):text=text.replace(base,'<PROJECT_ROOT>')
    return re.sub(r'(?i)[A-Z]:[\\/]+Users[\\/]+[^\\/\r\n"<>]+','<USER_HOME>',text)
def clean(value):
    if isinstance(value,str):return redact_text(value)
    if isinstance(value,list):return [clean(v) for v in value]
    if isinstance(value,dict):return {redact_text(str(k)):clean(v) for k,v in value.items()}
    return value
def public_sources():
    manifest=ROOT/'samples/dataset/manifest.json'
    if not manifest.exists():return {}
    return {str((ROOT/clip['file']).resolve()).casefold():clip['sha256'].lower()
            for clip in json.loads(manifest.read_text(encoding='utf-8-sig'))['clips']}

def public_test(metadata,known):
    origin=metadata.get('input_file',metadata.get('source_file',''))
    digest=metadata.get('input_sha256',metadata.get('source_sha256',''))
    return bool(origin and digest and known.get(str(Path(origin).resolve()).casefold())==str(digest).lower())

def main():
    OUT.mkdir(parents=True,exist_ok=True);records=[];known=public_sources()
    for source in (ROOT/'experiments').rglob('*'):
        if not source.is_file() or not(source.suffix=='.csv' or source.name in ALLOWED_NAMES):continue
        relative=source.relative_to(ROOT/'experiments')
        # Configured experiments may contain private user-selected file names or derived data.
        policies=[parent/'research-policy.json' for parent in (source.parent,*source.parents) if parent.is_relative_to(ROOT/'experiments')]
        policy=next((p for p in policies if p.is_file()),None)
        if policy is not None and not json.loads(policy.read_text(encoding='utf-8-sig')).get('public_export_allowed',False):continue
        if relative.parts[0]=='configured' and policy is None:continue
        # Live会话可能涉及私人活动；默认不发布。Test只发布已知公开项目样本的实验。
        if relative.parts[0]=='sessions':continue
        if relative.parts[0] in ('tests','performance'):
            summary=source.parent/'summary.json'
            if not summary.exists():continue
            metadata=json.loads(summary.read_text(encoding='utf-8-sig'))
            # Folder name alone is not provenance: require manifest path AND input SHA256.
            if not public_test(metadata,known):continue
        destination=OUT/relative;destination.parent.mkdir(parents=True,exist_ok=True)
        try:
            if source.suffix=='.json':destination.write_text(json.dumps(clean(json.loads(source.read_text(encoding='utf-8-sig'))),ensure_ascii=False,indent=2),encoding='utf-8')
            else:destination.write_text(redact_text(source.read_text(encoding='utf-8-sig')),encoding='utf-8-sig')
        except (ValueError,UnicodeError):continue
        records.append(dict(file=relative.as_posix(),original_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),export_sha256=hashlib.sha256(destination.read_bytes()).hexdigest()))
    # 仅替换用户路径的研究发布副本；原始test-log.txt保留本地并由.gitignore排除。
    for directory in (ROOT/'research/verification').glob('*'):
        if not directory.is_dir():continue
        original=directory/'test-log.txt'
        if original.exists():
            (directory/'test-log-redacted.txt').write_text(redact_text(original.read_text(encoding='utf-8')).rstrip()+'\n',encoding='utf-8')
        result=directory/'results.json'
        if result.exists():
            data=json.loads(result.read_text(encoding='utf-8'));data=clean(data);data['absolute_user_paths_redacted']=True
            result.write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf-8')
    (OUT/'export-manifest.json').write_text(json.dumps(dict(method='Numeric measurements unchanged. Absolute project/user paths redacted. Original files retained locally.',files=records),indent=2),encoding='utf-8')
    print('Exported',len(records),'CSV/JSON records without audio, credentials or absolute user paths')
if __name__=='__main__':main()
