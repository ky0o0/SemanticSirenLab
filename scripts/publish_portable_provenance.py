"""Keep original numeric bytes while supporting Git's CRLF-to-LF text normalization."""
import argparse,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def digest(data):return hashlib.sha256(data).hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);a=p.parse_args();folder=a.directory.resolve();target=folder/'portable-provenance.json'
    if not folder.is_relative_to(ROOT/'research/data'):raise ValueError('Only a project research-data folder is supported')
    if target.exists():raise FileExistsError('Preserve prior portable provenance')
    files={}
    for file in sorted(folder.iterdir()):
        if not file.is_file() or file.suffix not in {'.csv','.json','.png'}:continue
        data=file.read_bytes();canonical=data.replace(b'\r\n',b'\n') if file.suffix in {'.csv','.json'} else data
        files[file.name]=dict(original_bytes_sha256=digest(data),canonical_LF_sha256=digest(canonical),original_bytes=len(data),canonical_bytes=len(canonical))
    result=dict(scope='Original Windows publication bytes retained; canonical LF text digests allow comparison across Git checkouts without altering numeric files',text_canonicalization='Only CRLF -> LF for CSV/JSON; binary PNG unchanged; original raw SHA values are not replaced',files=files,new_inference_calls=0)
    target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n');print(json.dumps(dict(passed=True,files=len(files),numeric_files_modified=0)))
if __name__=='__main__':main()
