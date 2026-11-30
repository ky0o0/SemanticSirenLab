"""E113: resumable, silent exploratory comparison. Never imports any audio device API.

Official EfficientAT source stays byte-identical in ignored .runtime. Existing
YAMNet results are reused only after reconstructing and matching every PCM hash.
"""
import argparse
import contextlib
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / 'config/efficientat-research.json'
OUT = ROOT / 'research/data/efficientat-e113'
PROTOCOL = ROOT / 'research/protocols/efficientat-e113.json'
LOCAL = ROOT / '.runtime/efficientat/study-e113'
BASE = ROOT / 'research/data/new-source-float-v053'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.partial')
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    tmp.replace(path)


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def csv_write(path, values):
    with path.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(values[0]))
        writer.writeheader()
        writer.writerows(values)


def fingerprints():
    names = ['config/efficientat-research.json', 'scripts/efficientat_study.py',
             'research/data/new-source-float-v053/windows.csv',
             'research/data/new-source-float-v053/sources.json']
    return {n: sha(ROOT / n) for n in names}


def prepare():
    if PROTOCOL.exists():
        raise FileExistsError('Preserve existing preregistration')
    sources = read(BASE / 'sources.json')
    baseline = [r for r in rows(BASE / 'windows.csv') if int(r['artificial_zero_frames']) == 0]
    assert len(sources) == 75 and len({s['source_group'] for s in sources}) == 65
    assert len(baseline) == 675
    for s in sources:
        if sha(ROOT / s['file']) != s['sha256']:
            raise ValueError('Original source changed')
    write(PROTOCOL, dict(stage='Exploratory frozen source comparison; no training or model selection on a held-out test',
        models=['mn04_as', 'mn10_as'], control='Previously saved original YAMNet Keras, exact reconstructed 15600-frame hashes',
        recordings=75, independent_source_groups=65, contexts_per_recording=9,
        primary_context='42998 input frames at 44100Hz; trim resampled YAMNet to15600, EfficientAT to31200. Both nominal975ms. Hop21168frames=480ms.',
        conditions=['native32: original PCM44.1k→32k, official EfficientAT frontend',
                    'band16: exact YAMNet input16k→32k (tests lost >8kHz band and frontend differences)',
                    'whole5s: full original five-second clip at32k; different context/aggregation, supplementary only'],
        baseline_preparation='Exact prior global0.98 peak ceiling + stereo PCM16 roundtrip; no per-model loudness normalization. Log any post-resample range scale.',
        target_mapping='AudioSet MIDs, not YAMNet index390/302 copied into527-class EfficientAT',
        score_semantics='Independent sigmoid values, uncalibrated and not comparable as equal confidence.',
        labels='ESC metadata categories only. No independently verified event boundaries or target-free backgrounds. Do not report FPR/FNR, event recall or acoustic latency.',
        summaries='Category-stratified clip maximum/mean scores; fixed0.20 crossings and clip-relative first crossing as descriptive behavior. All failures retained. No threshold search.',
        timing='Single-thread CPU float32, one process per model, init and first zero975ms forward separated; batch per-window preprocessing+network and RSS/CPU. One cold process per candidate is preliminary, no n3 cold claim.',
        fairness_limits='Native rate/frontend differs by design. Whole5s vs maximum of nine YAMNet patches is not matched-context accuracy. Prior sources explored; not untouched confirmatory test. Unknown AudioSet pretraining overlap.',
        checkpoint_policy='Per-model per-source atomic local JSON, full527 scores retained locally; refuse changed hashes; completed checkpoints never inferred again.',
        training='None in E113. Before any later fit, source-level train/validation/test isolation including all takes/mixes, lock thresholds on validation, untouched new test preferred.',
        physical_audio_opened=False, default_backend_changed=False, hashes=fingerprints()))
    OUT.mkdir(parents=True, exist_ok=True)
    print('Prepared E113:75 recordings/65groups,675 natural contexts; no inference.')


class Efficient:
    def __init__(self, name):
        started = time.perf_counter()
        self.config = read(CONFIG)
        cfg = self.config['models'][name]
        source = ROOT / '.runtime/efficientat' / ('EfficientAT-' + self.config['commit'])
        archive = ROOT / '.runtime/efficientat/source-a425fdc.zip'
        if sha(archive) != self.config['source_sha256']:
            raise ValueError('Official archive checksum changed')
        # All imported official Python/metadata files must match the pinned archive.
        import zipfile
        with zipfile.ZipFile(archive) as z:
            prefix = source.name + '/'
            for member in z.infolist():
                if member.filename.endswith(('.py', '.csv')):
                    relative = member.filename.removeprefix(prefix)
                    if relative == member.filename or not (source / relative).is_file() or (source / relative).read_bytes() != z.read(member):
                        raise ValueError('Pinned official source differs: ' + relative)
        weight = ROOT / '.runtime/efficientat/weights' / cfg['filename']
        if sha(weight) != cfg['sha256'] or weight.stat().st_size != cfg['bytes']:
            raise ValueError('Official weight checksum/size changed')
        os.environ['CUDA_VISIBLE_DEVICES'] = '-1'
        os.environ['OMP_NUM_THREADS'] = '1'
        import torch
        import torchaudio
        import torchvision
        import numpy as np
        import psutil
        self.torch, self.np, self.process = torch, np, psutil.Process()
        torch.set_num_threads(1)
        torch.set_num_interop_threads(1)
        self.versions = dict(torch=torch.__version__, torchaudio=torchaudio.__version__, torchvision=torchvision.__version__)
        if self.versions != {k: self.config['runtime'][k] for k in self.versions}:
            raise ValueError('Frozen CPU dependency versions differ')
        sys.path.insert(0, str(source))
        previous = Path.cwd()
        try:
            os.chdir(source)  # Official helpers/utils.py opens relative metadata.
            from models.mn.model import get_model
            from models.preprocess import AugmentMelSTFT
            from helpers.utils import ids
            with contextlib.redirect_stdout(io.StringIO()):
                self.model = get_model(width_mult=cfg['width'])
                self.mel = AugmentMelSTFT(n_mels=128, sr=32000, win_length=800, hopsize=320)
            # Restricted tensor-only loader + STRICT complete mapping; no upstream permissive fallback.
            weights = torch.load(weight, map_location='cpu', weights_only=True)
            self.model.load_state_dict(weights, strict=True)
            self.model.eval()
            self.mel.eval()
            self.target_indices = {k: ids.index(mid) for k, mid in self.config['labels_by_audioset_mid'].items()}
            assert len(ids) == 527 and self.target_indices == dict(siren=396, car_horn=308)
        finally:
            os.chdir(previous)
        self.init_ms = (time.perf_counter() - started) * 1000
        self.params = sum(p.numel() for p in self.model.parameters())

    def scores(self, wave):
        np, torch = self.np, self.torch
        if wave.dtype != np.float32 or wave.ndim != 1 or len(wave) < 31200 or not np.isfinite(wave).all():
            raise ValueError('Expected finite mono float32, >=975ms at32kHz')
        if float(np.max(np.abs(wave))) > 1.00001:
            raise ValueError('Explicit recorded range scaling required')
        started = time.perf_counter()
        with torch.no_grad():
            spec = self.mel(torch.from_numpy(wave[None, :]))
            logits, _features = self.model(spec.unsqueeze(0))
            scores = torch.sigmoid(logits.float()).squeeze().cpu().numpy()
        ms = (time.perf_counter() - started) * 1000
        if scores.shape != (527,) or not np.isfinite(scores).all() or np.any((scores < 0) | (scores > 1)):
            raise ValueError('Invalid official EfficientAT527 sigmoid result')
        return scores, ms


def prepared_wave(source):
    import numpy as np
    import soundfile as sf
    if sha(ROOT / source['file']) != source['sha256']:
        raise ValueError('Source hash changed')
    audio, rate = sf.read(ROOT / source['file'], dtype='float32', always_2d=True)
    if rate != 44100 or audio.shape != (220500, 1):
        raise ValueError('Unexpected source format')
    stereo = np.repeat(audio, 2, axis=1)
    stereo *= min(1, .98 / max(float(np.abs(stereo).max()), 1e-12))
    memory = io.BytesIO()
    sf.write(memory, stereo, 44100, format='WAV', subtype='PCM_16')
    prepared_sha = hashlib.sha256(memory.getvalue()).hexdigest()
    memory.seek(0)
    decoded, _ = sf.read(memory, dtype='float32', always_2d=True)
    return decoded[:, 0] * .5 + decoded[:, 1] * .5, prepared_sha


def run(name):
    protocol = read(PROTOCOL)
    if protocol['hashes'] != fingerprints():
        raise ValueError('Preregistered source/config/input fingerprints changed')
    sources = read(BASE / 'sources.json')
    baseline = [r for r in rows(BASE / 'windows.csv') if int(r['artificial_zero_frames']) == 0]
    model_dir = LOCAL / name
    model_dir.mkdir(parents=True, exist_ok=True)
    pending = [s for s in sources if not (model_dir / (s['id'] + '.json')).exists()]
    if not pending:
        print(name + ': all checkpoints already complete; no repeated inference')
        return
    # Bounded study. A launcher must supply a timeout, each source saves atomically.
    deadline = time.monotonic() + 240
    adapter = Efficient(name)
    np = adapter.np
    from scipy.signal import resample_poly
    sys.path.insert(0, str(ROOT / 'backend'))
    from preprocessing import classifier_range
    warm, warm_ms = adapter.scores(np.zeros(31200, np.float32))
    session = time.time_ns()
    write(model_dir / ('session-' + str(session) + '.json'), dict(model=name, init_ms=adapter.init_ms,
        first_zero_inference_ms=warm_ms, post_warm_rss=adapter.process.memory_info().rss,
        parameters=adapter.params, versions=adapter.versions, target_indices=adapter.target_indices,
        protocol_sha256=sha(PROTOCOL), physical_audio_opened=False))
    for source in pending:
        if time.monotonic() > deadline:
            raise TimeoutError('240s bounded study reached; completed sources retained')
        mono, wav_sha = prepared_wave(source)
        selected = [r for r in baseline if r['source_id'] == source['id']]
        assert len(selected) == 9
        results = []
        cpu_start, wall = time.process_time(), time.perf_counter()
        for i, old in enumerate(selected):
            end = int(old['input_end_frame'])
            block = mono[end-42998:end]
            assert len(block) == 42998
            wave16 = resample_poly(block, 160, 441).astype(np.float32, copy=False)[:15600]
            wave16, scale16 = classifier_range(wave16)
            if hashlib.sha256(wave16.tobytes()).hexdigest() != old['input_pcm_sha256'] or wav_sha != old['prepared_wav_sha256'] or scale16 != float(old['resample_common_scale']):
                raise ValueError('Existing original YAMNet PCM identity mismatch')
            conditions = [('native32', block, 320, 441), ('band16', wave16, 2, 1)]
            if i % 2:
                conditions.reverse()
            for condition, signal, up, down in conditions:
                prep_start = time.perf_counter()
                wave = resample_poly(signal, up, down).astype(np.float32, copy=False)[:31200]
                wave, scale = classifier_range(wave)
                prepare_ms = (time.perf_counter()-prep_start)*1000
                scores, ms = adapter.scores(wave)
                results.append(dict(source_id=source['id'], source_group=source['source_group'],
                    category_metadata=source['category'], model=name, condition=condition,
                    input_end_frame=end, context_seconds=.975, range_scale=scale,
                    shared_yamnet_pcm_sha256=old['input_pcm_sha256'], efficient_input_sha256=hashlib.sha256(wave.tobytes()).hexdigest(),
                    siren_score=float(scores[396]), car_horn_score=float(scores[308]),
                    keras_siren_score=float(old['keras_siren_score']), keras_car_horn_score=float(old['keras_horn_score']),
                    prepare_ms=prepare_ms, frontend_network_ms=ms, rss_bytes=adapter.process.memory_info().rss,
                    full_scores=scores.tolist(), session=session))
        prep_start = time.perf_counter()
        full = resample_poly(mono, 320, 441).astype(np.float32, copy=False)[:160000]
        full, scale = classifier_range(full)
        prep_ms = (time.perf_counter()-prep_start)*1000
        scores, ms = adapter.scores(full)
        results.append(dict(source_id=source['id'], source_group=source['source_group'],
            category_metadata=source['category'], model=name, condition='whole5s', input_end_frame=220500,
            context_seconds=5., range_scale=scale, shared_yamnet_pcm_sha256='',
            efficient_input_sha256=hashlib.sha256(full.tobytes()).hexdigest(),
            siren_score=float(scores[396]), car_horn_score=float(scores[308]),
            keras_siren_score='', keras_car_horn_score='', prepare_ms=prep_ms,
            frontend_network_ms=ms, rss_bytes=adapter.process.memory_info().rss,
            full_scores=scores.tolist(), session=session))
        elapsed = time.perf_counter() - wall
        write(model_dir / (source['id'] + '.json'), dict(source_sha256=source['sha256'], protocol_sha256=sha(PROTOCOL),
            cpu_one_core_pct=(time.process_time()-cpu_start)/elapsed*100, wall_seconds=elapsed, rows=results))
        write(OUT / (name+'-progress.json'), dict(completed=len(list(model_dir.glob('esc_*.json'))), recordings=75,
            physical_audio_opened=False))
    print(name + ': complete75 source checkpoints; no physical audio')


def report():
    import numpy as np
    if read(PROTOCOL)['hashes'] != fingerprints():
        raise ValueError('Protocol fingerprints changed')
    all_rows, session_rows = [], []
    for model in read(CONFIG)['models']:
        for file in sorted((LOCAL/model).glob('session-*.json')):
            session_rows.append(read(file))
        for s in read(BASE/'sources.json'):
            cp = read(LOCAL/model/(s['id']+'.json'))
            if cp['source_sha256'] != s['sha256'] or cp['protocol_sha256'] != sha(PROTOCOL) or len(cp['rows']) != 19:
                raise ValueError('Incomplete/changed checkpoint')
            for row in cp['rows']:
                scores = row['full_scores']
                if len(scores) != 527 or scores[396] != row['siren_score'] or scores[308] != row['car_horn_score']:
                    raise ValueError('Stored scalar/full score mismatch')
                public = {k:v for k,v in row.items() if k != 'full_scores'}
                public['source_batch_cpu_one_core_pct'] = cp['cpu_one_core_pct']
                all_rows.append(public)
    csv_write(OUT/'windows.csv', all_rows)
    csv_write(OUT/'sessions.csv', [{k:json.dumps(v) if isinstance(v,dict) else v for k,v in s.items()} for s in session_rows])
    clips = []
    for model in read(CONFIG)['models']:
        for condition in ('native32','band16','whole5s'):
            for s in read(BASE/'sources.json'):
                group = [r for r in all_rows if r['model']==model and r['condition']==condition and r['source_id']==s['id']]
                item = dict(model=model, condition=condition, source_id=s['id'], source_group=s['source_group'], category_metadata=s['category'])
                for target in ('siren','car_horn'):
                    values = [r[target+'_score'] for r in group]
                    item[target+'_max'] = max(values)
                    item[target+'_mean'] = float(np.mean(values))
                    crossings = [r['input_end_frame']/44100 for r in group if r[target+'_score'] >= .2]
                    item[target+'_first_020_clip_seconds'] = min(crossings) if crossings else ''
                    item[target+'_windows_ge020'] = len(crossings)
                    if condition != 'whole5s':
                        item['keras_'+target+'_max'] = max(r['keras_'+target+'_score'] for r in group)
                clips.append(item)
    # Whole5s has no equal-context original score; blank fields keep table explicit.
    keys = list(dict.fromkeys(k for c in clips for k in c))
    csv_write(OUT/'clips.csv', [{k:c.get(k,'') for k in keys} for c in clips])
    summary = dict(complete=True, recordings=75, source_groups=65, model_count=2,
        scored_model_context_conditions=len(all_rows), matched_original_contexts=675,
        physical_audio_opened=False, default_backend_changed=False, training_performed=False,
        semantic_accuracy=None, event_false_positive_rate=None, event_miss_rate=None, acoustic_latency=None,
        limitations=read(PROTOCOL)['fairness_limits'], timings={}, category_behavior=[])
    for model in read(CONFIG)['models']:
        summary['timings'][model] = {}
        for cond in ('native32','band16','whole5s'):
            group=[r for r in all_rows if r['model']==model and r['condition']==cond]
            ms=np.array([r['frontend_network_ms'] for r in group])
            summary['timings'][model][cond]=dict(count=len(group),mean_ms=float(ms.mean()),p50_ms=float(np.median(ms)),
                p95_ms=float(np.percentile(ms,95)),p99_ms=float(np.percentile(ms,99)),max_ms=float(ms.max()),
                mean_processing_rtf=float(ms.mean()/1000/group[0]['context_seconds']),peak_rss_bytes=max(r['rss_bytes'] for r in group))
        for cond in ('native32','band16','whole5s'):
            for cat in sorted({c['category_metadata'] for c in clips}):
                group=[c for c in clips if c['model']==model and c['condition']==cond and c['category_metadata']==cat]
                summary['category_behavior'].append(dict(model=model,condition=cond,category_metadata=cat,recordings=len(group),
                    siren_clips_ge020=sum(c['siren_max']>=.2 for c in group),car_horn_clips_ge020=sum(c['car_horn_max']>=.2 for c in group)))
    write(OUT/'summary.json',summary)
    print(json.dumps({k:v for k,v in summary.items() if k!='category_behavior'},indent=2))


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=['prepare','run','report'])
    p.add_argument('--model',choices=['mn04_as','mn10_as'])
    args=p.parse_args()
    if args.action=='prepare': prepare()
    elif args.action=='run':
        if not args.model: p.error('--model required')
        run(args.model)
    else: report()
