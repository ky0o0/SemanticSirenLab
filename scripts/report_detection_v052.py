"""Export only completed, known-source v052 runs; immutable destinations and raw numeric CSV."""
import argparse,csv,hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def j(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def copy_immutable(src,dst):
    dst.parent.mkdir(parents=True,exist_ok=True)
    if dst.exists():
        if sha(src)!=sha(dst):raise RuntimeError('Refusing to overwrite prior result: '+dst.name)
    else:shutil.copyfile(src,dst)
def main():
    p=argparse.ArgumentParser();p.add_argument('--pipeline',type=Path);p.add_argument('--mobile',type=Path);args=p.parse_args()
    if not(args.pipeline or args.mobile):p.error('Specify a completed run')
    manifest=j(ROOT/'samples/dataset/manifest.json');known={c['sha256'] for c in manifest['clips']}
    for mode,folder in [('pipeline',args.pipeline),('mobile',args.mobile)]:
        if folder is None:continue
        folder=folder.resolve()
        if not folder.is_relative_to(ROOT/'experiments'):raise RuntimeError('Only project experiments may be exported')
        if not j(folder/'status.json').get('complete') or not j(folder/'research-policy.json').get('public_export_allowed'):raise RuntimeError('Incomplete or unapproved run')
        s=j(folder/'summary.json');provenance=j(folder/'provenance.json');dest=ROOT/'research/data'/folder.name
        if mode=='pipeline':
            if s['input_sha256'] not in known:raise RuntimeError('Unknown source digest')
            archive=ROOT/'.runtime/development'/('detection-v052-measured-'+provenance['build/SemanticSirenLab.jar']+'.jar')
            if not archive.exists() or sha(archive)!=provenance['build/SemanticSirenLab.jar']:raise RuntimeError('Measured JAR not preserved')
            for name,digest in provenance.items():
                if name=='build/SemanticSirenLab.jar':continue
                source=ROOT/name;snapshot=ROOT/'research/source-snapshots'/('v052-pipeline-'+provenance['build/SemanticSirenLab.jar'][:12])/name
                if snapshot.exists() and sha(snapshot)==digest:continue
                if sha(source)!=digest:raise RuntimeError('Measured source not preserved: '+name)
                copy_immutable(source,snapshot)
            files=('summary.json','provenance.json','input-clock.csv','windows.csv','system-cpu.csv')
        else:
            for c in j(folder/'sources.json'):
                if c['sha256'] not in known or sha(ROOT/c['file'])!=c['sha256']:raise RuntimeError('Unknown/changed source')
            if sha(ROOT/'scripts/compare_mobile_yamnet.py')!=provenance['script_sha256']:raise RuntimeError('Candidate study code changed before snapshot')
            copy_immutable(ROOT/'scripts/compare_mobile_yamnet.py',ROOT/'research/source-snapshots/v052-mobile/scripts/compare_mobile_yamnet.py')
            files=('summary.json','provenance.json','protocol.json','sources.json','windows.csv')
        for name in files:copy_immutable(folder/name,dest/name)
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        with (folder/('input-clock.csv' if mode=='pipeline' else 'windows.csv')).open(encoding='utf-8') as f:rows=list(csv.DictReader(f))
        figures=ROOT/'research/figures';figures.mkdir(exist_ok=True)
        if mode=='pipeline':
            t=[float(r['actual_elapsed_ms'])/1000 for r in rows];late=[float(r['late_ms']) for r in rows]
            fig,axes=plt.subplots(2,1,figsize=(10,6),layout='constrained')
            axes[0].plot(t,late,lw=.45);axes[0].axhline(20,color='red',ls='--',label='20 ms delivery lateness budget');axes[0].set(xlabel='Recorded input clock (s)',ylabel='Delivery lateness (ms)');axes[0].legend()
            axes[1].plot(t,[float(r['java_heap_bytes'])/1048576 for r in rows],lw=.5);axes[1].set(xlabel='Recorded input clock (s)',ylabel='Java used heap (MiB)');fig.savefig(figures/(folder.name+'.png'),dpi=160);plt.close(fig)
            interpretation={'passed_scope':'processing integrity only; deadline condition reported independently','input_clock_deadlines_all_met':s['input_clock_deadlines_all_met'],'measured_jar_sha256':provenance['build/SemanticSirenLab.jar'],'gui_preferences_included':False,'gc':'Aggregate JMX count/time across input only. No per-pause or paging attribution.','handler_timing':'producer_copy_ms covers source copying; backend_offer_ms is Java offer only; input_handler_ms includes offer/state/heap sampling but excludes CSV flush/status file writing. All scheduling and carryover work can affect lateness.','desktop_load':'Not controlled idle desktop; concurrent documentation, web/source metadata queries and project-local 43.9MB JRE download/extraction occurred. No concurrent AI inference/compilation. No causal attribution of individual spikes to these activities.','version_comparison':'Old inline-probe 15min and new async 30min have different duration, heap cap and uncontrolled system load. Do not claim model speedup from their mean difference.'}
            (dest/'interpretation.json').write_text(json.dumps(interpretation,indent=2),encoding='utf-8')
        else:
            fig,axes=plt.subplots(1,2,figsize=(10,4),layout='constrained');axes[0].scatter([float(r['keras_siren']) for r in rows],[float(r['lite_siren']) for r in rows],s=5,label='Siren');axes[0].scatter([float(r['keras_horn']) for r in rows],[float(r['lite_horn']) for r in rows],s=5,label='Car Horn');axes[0].plot([0,1],[0,1],'k--',lw=.7);axes[0].set(xlabel='Keras raw score',ylabel='Mobile Lite raw score');axes[0].legend();axes[1].boxplot([[float(r['keras_ms']) for r in rows],[float(r['lite_ms']) for r in rows]],showfliers=True);axes[1].set_xticks([1,2],['Keras wrapper','Lite wrapper']);axes[1].set(ylabel='Local predict wrapper (ms)');fig.savefig(figures/(folder.name+'.png'),dpi=160);plt.close(fig)
        print(json.dumps({'exported':folder.name,'raw_csv_rows':len(rows),'audio_exported':False}))
if __name__=='__main__':main()
