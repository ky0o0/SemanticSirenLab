"""Export fixed, known-source float conversion studies without weights or audio."""
import csv,hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def copy(a,b):
    b.parent.mkdir(parents=True,exist_ok=True)
    if b.exists():
        if sha(a)!=sha(b):raise RuntimeError('Preserved export differs: '+b.name)
    else:shutil.copyfile(a,b)
def main():
    known={x['id']:x for x in read(ROOT/'samples/dataset/manifest.json')['clips']}
    exports={
      'original-graph-control-v053':['protocol.json','provenance.json','sources.json','summary.json','windows.csv'],
      'litert-standalone-v052':['protocol.json','provenance.json','sources.json','summary.json','windows.csv'],
      'float-setup-validation-v053':['provenance.json','summary.json'],
      'float-original-graph-setup-v053':['provenance.json','summary.json'],
      'original-graph-cross-runtime7-v053':['reference.json','summary.json']}
    inventory=[]
    for name,files in exports.items():
        folder=ROOT/'experiments'/name
        if (folder/'sources.json').exists():
            if read(folder/'research-policy.json')['public_export_allowed'] is not True:raise RuntimeError('Unapproved source study')
            for row in read(folder/'sources.json'):
                if row['id'] not in known or row['sha256']!=known[row['id']]['sha256'] or sha(ROOT/row['file'])!=row['sha256']:raise RuntimeError('Source manifest changed')
        for file in files:
            source=folder/file;dest=ROOT/'research/data'/name/file;copy(source,dest)
            inventory.append({'file':dest.relative_to(ROOT).as_posix(),'sha256':sha(dest)})
    # Current control source is still byte-identical to the measured revision.
    provenance=read(ROOT/'experiments/original-graph-control-v053/provenance.json')
    control=ROOT/'scripts/original_graph_control.py'
    if sha(control)!=provenance['script_sha256']:raise RuntimeError('Measured original-graph control source changed')
    copy(control,ROOT/'research/source-snapshots/v053-original-graph/scripts/original_graph_control.py')
    out=ROOT/'research/verification/detection-v053';out.mkdir(parents=True,exist_ok=True)
    for name in ('original-graph-lifecycle-v053.json','result-delivery-v053.json','file-flow-v053.json'):
        source=ROOT/'.runtime/development'/name
        if source.is_file():copy(source,out/name)
    original=read(ROOT/'experiments/original-graph-control-v053/summary.json')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    with (ROOT/'experiments/original-graph-control-v053/windows.csv').open() as f:rows=list(csv.DictReader(f))
    # Column names are fixed in the measured study, not inferred from results.
    fig,ax=plt.subplots(1,2,figsize=(10,4),layout='constrained')
    names=list(original['maximum_all521_errors'])
    ax[0].bar(names,[original['maximum_all521_errors'][x] for x in names]);ax[0].axhline(original['tolerance'],color='red',ls='--',label='Predeclared 1e-4');ax[0].set(ylabel='Maximum absolute score error (521 classes)',title='739 paired inputs; not accuracy');ax[0].legend()
    keys=list(original['wrapper_ms']);ax[1].bar(keys,[original['wrapper_ms'][x]['mean'] for x in keys]);ax[1].set(ylabel='Mean wrapper call (ms)',title='Same process, CPU1; no RAM comparison')
    fig.savefig(ROOT/'research/figures/original-graph-v053.png',dpi=160);plt.close(fig)
    (out/'float-export-inventory.json').write_text(json.dumps({'files':inventory,'recording_windows':732,'mathematical_inputs':7,'weights_or_audio_exported':False},indent=2),encoding='utf-8')
    print(json.dumps({'exported_studies':len(exports),'exported_files':len(inventory),'physical_audio':False}))
if __name__=='__main__':main()
