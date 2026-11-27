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
def main():
    OUT.mkdir(parents=True,exist_ok=True);records=[]
    for source in (ROOT/'experiments').rglob('*'):
        if not source.is_file() or not(source.suffix=='.csv' or source.name in ALLOWED_NAMES):continue
        relative=source.relative_to(ROOT/'experiments');destination=OUT/relative;destination.parent.mkdir(parents=True,exist_ok=True)
        try:
            if source.suffix=='.json':destination.write_text(json.dumps(clean(json.loads(source.read_text(encoding='utf-8-sig'))),ensure_ascii=False,indent=2),encoding='utf-8')
            else:destination.write_text(redact_text(source.read_text(encoding='utf-8-sig')),encoding='utf-8-sig')
        except (ValueError,UnicodeError):continue
        records.append(dict(file=relative.as_posix(),original_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),export_sha256=hashlib.sha256(destination.read_bytes()).hexdigest()))
    # 仅删除/替换用户路径的研究发布副本；原始日志另在.runtime保存，不上传。
    for directory in (ROOT/'research/verification').glob('*'):
        if not directory.is_dir():continue
        original=directory/'test-log.txt'
        if original.exists():
            (directory/'test-log-redacted.txt').write_text(redact_text(original.read_text(encoding='utf-8')),encoding='utf-8')
        result=directory/'results.json'
        if result.exists():
            data=json.loads(result.read_text(encoding='utf-8'));data=clean(data);data['absolute_user_paths_redacted']=True
            result.write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf-8')
    (OUT/'export-manifest.json').write_text(json.dumps(dict(method='Numeric measurements unchanged. Absolute project/user paths redacted. Original files retained locally.',files=records),indent=2),encoding='utf-8')
    print('Exported',len(records),'CSV/JSON records without audio, credentials or absolute user paths')
if __name__=='__main__':main()
