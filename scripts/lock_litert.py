"""Verify isolated Windows wheels against PyPI before producing a complete hash lock."""
import concurrent.futures,datetime,email,hashlib,json,re,urllib.parse,urllib.request,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def check(path):
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    with zipfile.ZipFile(path) as z:
        names=[n for n in z.namelist() if n.endswith('.dist-info/METADATA')]
        if len(names)!=1:raise ValueError('Wheel metadata ambiguity')
        meta=email.message_from_bytes(z.read(names[0]));name=meta['Name'];version=meta['Version']
    if not re.fullmatch(r'[A-Za-z0-9_.-]+',name) or not re.fullmatch(r'[A-Za-z0-9_.+-]+',version):raise ValueError('Unexpected package identity')
    url='https://pypi.org/pypi/'+urllib.parse.quote(name,safe='')+'/'+urllib.parse.quote(version,safe='')+'/json'
    with urllib.request.urlopen(url,timeout=40) as r:record=json.load(r)
    entries=[f for f in record['urls'] if f['filename']==path.name]
    if len(entries)!=1 or entries[0]['digests']['sha256']!=digest or entries[0]['size']!=path.stat().st_size:raise ValueError('PyPI SHA/size mismatch: '+name)
    if name.lower().replace('_','-')=='ai-edge-litert' and digest!='5b95efe7bada7e4dc011b670f340fb82eaca571f35f5822b865b50b025a9d672':raise ValueError('Unexpected pinned Windows LiteRT artifact')
    return {'name':name,'version':version,'filename':path.name,'bytes':path.stat().st_size,'sha256':digest,'url':entries[0]['url'],'license_classifiers':[c for c in record['info'].get('classifiers',[]) if c.startswith('License ::')],'license_expression':record['info'].get('license_expression')}
def main():
    wheels=list((ROOT/'.runtime/litert-wheelhouse').glob('*.whl'))
    if not wheels:raise RuntimeError('Download only-binary wheels first')
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:packages=sorted(pool.map(check,wheels),key=lambda x:x['name'].lower())
    names=[x['name'].lower().replace('_','-') for x in packages]
    if len(set(names))!=len(names):raise ValueError('Multiple cached versions of one package; preserve cache and choose a new wheel directory')
    lock='# Python 3.10 / Windows x64, all wheels SHA-verified against PyPI. No TensorFlow/GPU/NPU extras.\n'+'\n'.join(f"{x['name']}=={x['version']} --hash=sha256:{x['sha256']}" for x in packages)+'\n'
    (ROOT/'requirements-litert-lock.txt').write_text(lock,encoding='utf-8')
    (ROOT/'vendor/litert-runtime-manifest.json').write_text(json.dumps({'checked_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'target':'CPython310 Windows x64 CPU Interpreter','official_source':'https://github.com/google-ai-edge/LiteRT','code_license':'Apache-2.0; dependency licenses separately listed','packages':packages,'digest_note':'HTTPS PyPI artifact metadata, not publisher signature; no wheels or runtime env committed'},indent=2),encoding='utf-8')
    print(json.dumps({'verified_wheels':len(packages),'all_match_pypi_sha256':True,'tensorflow_env_modified':False,'pytorch_env_modified':False}))
if __name__=='__main__':main()
