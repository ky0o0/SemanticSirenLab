"""迁移源码或脱敏研究数据包：不包含录音、凭证、运行时或模型。"""
import argparse,hashlib,json,os,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def public_root_file(path):
    # Never sweep ignored local credential/settings JSON into a portable archive.
    if path.is_symlink():return False
    if path.suffix=='.json':return path.name in {'AUTOMATION_STATUS.json','RELEASE_SOURCE.json'}
    if path.suffix=='.txt':return path.name.startswith('requirements-') or path.name in {'LICENSE.txt','NOTICE.txt'}
    return path.suffix in {'.md','.cmd'}
def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=ROOT.parent/'SemanticSirenLab-migration.zip');p.add_argument('--data',action='store_true');args=p.parse_args()
    if args.output.exists():raise FileExistsError('Preserve existing delivery; choose a new output file')
    roots=['backend','java','native','scripts','tests','config','docs','research','samples','vendor/licenses','vendor/speechbrain']
    files=[f for f in ROOT.iterdir() if f.is_file() and public_root_file(f)]
    files += [ROOT/'.gitignore',ROOT/'.gitattributes',ROOT/'vendor/manifest.json']
    files += list((ROOT/'vendor').glob('*manifest.json'))
    for folder in roots:
        for current,dirs,names in os.walk(ROOT/folder):
            dirs[:]=[d for d in dirs if d not in ('__pycache__','.git')]
            for name in names:
                path=Path(current)/name
                if path.suffix.lower() not in ('.pyc','.html','.wav','.mp3','.flac','.ogg','.m4a','.pt','.pth','.onnx','.h5','.tflite','.ckpt','.pb','.dpapi','.log') and name!='test-log.txt' and not name.startswith('.'):files.append(path)
    if args.data:
        files=[f for sub in ('research/data','research/tables','research/figures','research/verification','research/tail-analysis')
               for f in (ROOT/sub).rglob('*') if f.is_file() and f.suffix in ('.csv','.json','.jsonl','.png','.svg')]
        files += [ROOT/name for name in ('RESULTS.md','BENCHMARK.md','DATASET.md','RESEARCH.md','AUDIT.md') if (ROOT/name).exists()]
        # Keep the standalone data archive scientifically interpretable: methods,
        # model/source provenance and known-license manifests accompany raw numbers.
        files += [ROOT/name for name in (
            'docs/QUALITY_METHOD_V04.md','docs/QUALITY_RESULTS_V04.md','docs/STATE_PERFORMANCE_V04.md',
            'docs/DETECTION_MODE_V05.md','docs/DETECTION_RESULTS_V05.md','docs/DETECTION_EVALUATION_V05.md','docs/DETECTION_SUMMARY_JA.md',
            'docs/DETECTION_WINDOWS_V051.md','docs/DETECTION_PIPELINE_V051.md','docs/DETECTION_EOF_TELEMETRY_V051.md',
            'docs/DETECTION_RESULTS_V052.md','docs/MODEL_OPTIONS_V052.md','docs/REVIEW_PROTOCOL_V052.md','docs/WARNING_PREFERENCES_V052.md','docs/DETECTOR_ARCHITECTURE_V052.md','docs/RESEARCH_NOTE_V052_JA.md','config/mobile-yamnet.json',
            'docs/ORIGINAL_FLOAT_V053.md','docs/DETECTION_CLOCK_V053.md','docs/LEARNING_V053_ZH.md','docs/RESEARCH_NOTE_V053_JA.md','docs/DATASET_V053.md','docs/WORKSPACE_V053.md','docs/DETECTION_RESULTS_V053.md','docs/OUTPUT_SAFETY_V054.md','docs/SHORT_HOP_V054.md','docs/TARGET_TAXONOMY_V054.md','docs/BACKEND_FAILURE_V054.md','docs/CACHED_REPRODUCTION_V054.md','docs/JAPAN_INPUT_V055.md','docs/SIMULATION_V060.md','docs/LEARNING_SIMULATION_ZH.md','docs/RESEARCH_BROWSER_V060.md','docs/RESEARCH_NOTE_V060_JA.md','docs/TRANSPORT_STRESS_V060.md','samples/detection-hop-v054/manifest.json','config/ontology-source.json','vendor/licenses/audioset-ontology-NOTICE.txt','samples/esc-targets-v053/manifest.json','config/esc-targets-v053.json','vendor/litert-runtime-manifest.json',
            'research/quality-v04-summary.json','research/state-performance-v04-summary.json',
            'research/detection-v05-self-test.json','research/detection-v05-session-test.json','research/detection-v05-export-manifest.json',
            'research/detection-v051-export-manifest.json',
            'samples/dataset/manifest.json','samples/quality-v04/manifest.json','vendor/manifest.json','vendor/yamnet-manifest.json') if (ROOT/name).exists()]
        files += [f for f in (ROOT/'research/provenance-v04').rglob('*.json') if f.is_file()]
        files += [ROOT/name for name in ('docs/PRESETS_V062.md','docs/EXPORT_D74.md','config/preset-audio.json') if (ROOT/name).is_file()]
        files += [ROOT/name for name in ('docs/DUAL_TIMELINE_D86.md','docs/OUTPUT_MUTE_D88.md','docs/HEARING_SIMULATION_V070_ZH.md','docs/LEARNING_HEARING_ZH.md','docs/RESEARCH_HEARING_JA.md','docs/DEFAULTS_D90.md','config/xm6-isolation.json') if (ROOT/name).is_file()]
        files += [ROOT/name for name in ('docs/ADAPTIVE_D92_ZH.md','docs/RECOVERY_D91_D77_ZH.md') if (ROOT/name).is_file()]
        # A data-only delivery must include current methods and preregistrations,
        # not just legacy hardcoded report names. Audio/private maps stay outside
        # these explicitly public roots and are still rejected by the ZIP audit.
        files += list((ROOT/'docs').glob('*.md'))
        files += list((ROOT/'research/protocols').glob('*.json'))
        files += [ROOT/name for name in (
            'samples/ESC50-LICENSE.txt',
            'scripts/report_japan_control_r98.py','scripts/restore_saved_score_bytes.py',
            'scripts/report_causal_r100.py','scripts/report_boundary_r101.py',
            'scripts/publish_portable_provenance.py') if (ROOT/name).is_file()]
        files += [f for folder in (ROOT/'research/source-snapshots').glob('v04-*') for f in folder.rglob('*') if f.is_file() and f.suffix in ('.py','.java','.json')]
        files += [f for folder in (ROOT/'research/source-snapshots').glob('v05-*') for f in folder.rglob('*') if f.is_file() and f.suffix in ('.py','.java','.cs','.json')]
        files += [f for folder in (ROOT/'research/source-snapshots').glob('v051-*') for f in folder.rglob('*') if f.is_file() and f.suffix in ('.py','.java','.cs','.json')]
        files += [f for folder in (ROOT/'research/source-snapshots').glob('v052-*') for f in folder.rglob('*') if f.is_file() and f.suffix in ('.py','.java','.cs','.json')]
        files += [f for folder in (ROOT/'research/source-snapshots').glob('v053-*') for f in folder.rglob('*') if f.is_file() and f.suffix in ('.py','.java','.cs','.json')]
        files += [f for folder in (ROOT/'research/source-snapshots').glob('v054-*') for f in folder.rglob('*') if f.is_file() and (f.suffix in ('.py','.java','.cs','.json','.ps1','.cmd') or f.name.endswith('.java.txt'))]
        files += [f for f in (ROOT/'research/model-options-v052').glob('*') if f.is_file() and f.suffix in ('.json','.csv')]
    with zipfile.ZipFile(args.output,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for path in sorted(set(files)):
            z.write(path,'SemanticSirenLab/'+path.relative_to(ROOT).as_posix())
    with zipfile.ZipFile(args.output) as z:
        if z.testzip() is not None:raise RuntimeError('ZIP CRC failed')
        forbidden={'.wav','.mp3','.flac','.ogg','.m4a','.pt','.pth','.onnx','.h5','.tflite','.ckpt','.pb','.dpapi','.pem','.key'}
        if any('/.venv/' in n or '/.runtime/' in n or Path(n).suffix.lower() in forbidden for n in z.namelist()):
            raise RuntimeError('Nonportable or restricted asset included')
    print(json.dumps(dict(file=str(args.output),bytes=args.output.stat().st_size,sha256=hashlib.sha256(args.output.read_bytes()).hexdigest())))
if __name__=='__main__':main()
