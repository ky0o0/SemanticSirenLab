"""Package Git snapshot, restoring declared frozen research TEXT byte endings.

Git export attributes may change text endings. Never rewrite experiment hashes
or data values to make validation pass; restore only a checksum-proven LF/CRLF
serialization. No audio, weights or environments are read into the package.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

ROOT=Path(__file__).resolve().parents[1]
MANIFEST='research/verification/delivery-e118/frozen-text-bytes.json'


def restore(data,expected):
    if hashlib.sha256(data).hexdigest()==expected:return data
    if b'\0' in data:raise ValueError('Binary content is not text-normalizable')
    lf=data.replace(b'\r\r\n',b'\n').replace(b'\r\n',b'\n')
    # A historical StringIO→write_text CSV roundtrip translated CRLF twice.
    # Recover that serialization only if its recorded SHA matches exactly.
    for candidate in [lf,lf.replace(b'\n',b'\r\n'),lf.replace(b'\n',b'\r\r\n')]:
        if hashlib.sha256(candidate).hexdigest()==expected:return candidate
    raise ValueError('Content differs beyond line endings; preserve and investigate')


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():raise FileExistsError('Preserve existing archive')
    commit=subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip()
    temporary=ROOT/'.runtime'/('source-git-export-'+commit[:12]+'.zip')
    if temporary.exists():raise FileExistsError('Preserve previous export; inspect before retry')
    subprocess.run(['git','-C',str(ROOT),'archive','--format=zip','--prefix=SemanticSirenLab/','--output',str(temporary),commit],check=True)
    with zipfile.ZipFile(temporary) as original:
        manifest=json.loads(original.read('SemanticSirenLab/'+MANIFEST))
        with zipfile.ZipFile(a.output,'w') as output:
            restored=[]
            for entry in original.infolist():
                data=original.read(entry)
                name=entry.filename.removeprefix('SemanticSirenLab/')
                if name in manifest['files']:
                    try:converted=restore(data,manifest['files'][name]['sha256'])
                    except ValueError as e:raise ValueError(name+': '+str(e)) from e
                    if converted!=data:restored.append(name)
                    data=converted
                output.writestr(entry,data)
    entries=subprocess.check_output(['git','-C',str(ROOT),'ls-tree','-r','-z',commit])
    expected={}
    for item in entries.split(b'\0'):
        if not item:continue
        info,name=item.split(b'\t',1);expected[name.decode()]=info.split()[2].decode()
    exact=0;eol=0
    with zipfile.ZipFile(a.output) as z:
        assert z.testzip() is None
        files={n.removeprefix('SemanticSirenLab/'):n for n in z.namelist() if not n.endswith('/')}
        assert files.keys()==expected.keys()
        for name,entry in files.items():
            data=z.read(entry)
            def blob(value):return hashlib.sha1(b'blob '+str(len(value)).encode()+b'\0'+value).hexdigest()
            if blob(data)==expected[name]:exact+=1
            elif blob(data.replace(b'\r\n',b'\n'))==expected[name]:eol+=1
            else:raise ValueError('Archive not source-equivalent: '+name)
        for name,d in manifest['files'].items():assert hashlib.sha256(z.read(files[name])).hexdigest()==d['sha256']
    result=dict(source_commit=commit,source_files=len(expected),exact_git_blobs=exact,git_eol_only_equivalents=eol,
        frozen_text_files=len(manifest['files']),frozen_text_all_exact=True,text_restored_from_export=restored,
        zip_name=a.output.name,zip_bytes=a.output.stat().st_size,zip_sha256=hashlib.sha256(a.output.read_bytes()).hexdigest(),zip_crc_passed=True,
        weights_or_recordings_included=False,clean_thinkpad_hardware_verified=False)
    manifest_path=a.output.with_suffix('.json');manifest_path.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result))


if __name__=='__main__':main()
