"""Run predeclared R98 sources once, then reuse exact scores for digital controls.

No recording/playback; original user pointers restored by the Java research driver.
This is a local research runner, not a new dataset or a classifier accuracy test.
"""
import argparse
import csv
import hashlib
import json
import os
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        raise FileExistsError('Preserve existing research record: ' + path.name)
    path.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2) + '\n', encoding='utf-8')


def run(command, log, timeout=330):
    # Parent and any descendants belong to this exact Popen; no process-name kill.
    import psutil
    with log.open('xb') as stream:
        process = subprocess.Popen([str(c) for c in command], cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT)
        try:
            code = process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            try:
                for child in psutil.Process(process.pid).children(recursive=True):
                    child.kill()
            except psutil.NoSuchProcess:
                pass
            process.kill()
            process.wait(timeout=10)
            raise
        if code:
            raise RuntimeError(f'Child failed ({code}); own log retained: {log.name}')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--lease-owner', required=True)
    parser.add_argument('--lease-token', required=True)
    parser.add_argument('--source', choices=['japan_chiba', 'japan_kyoto2'], required=True)
    args = parser.parse_args()
    guard = [ROOT / '.venv/Scripts/python.exe', ROOT / 'scripts/development_guard.py']

    def lease(action):
        subprocess.run([str(c) for c in guard] + [action, '--owner', args.lease_owner, '--token', args.lease_token], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)

    lease('assert')
    protocol_path = ROOT / 'research/protocols/japan-adaptive-r98.json'
    protocol = read(protocol_path)
    execution = read(ROOT / 'research/protocols/japan-r98-execution.json')
    if execution['master_protocol_sha256'] != sha(protocol_path):
        raise ValueError('Master protocol changed')
    for name, digest in {**protocol['fingerprints'], **execution['fingerprints']}.items():
        if sha(ROOT / name) != digest:
            raise ValueError('Pinned research code/model changed: ' + name)
    source = next(r for r in protocol['sources'] if r['id'] == args.source)
    environment = ROOT / source['prepared_file']
    music = ROOT / protocol['music_prepared_file']
    for path, digest in [(ROOT / source['raw_file'], source['raw_sha256']), (environment, source['prepared_sha256']), (music, protocol['music_sha256'])]:
        if sha(path) != digest:
            raise ValueError('Source identity changed')
    state = ROOT / '.runtime/japan-r98-state' / args.source
    state.mkdir(parents=True, exist_ok=True)
    publish = ROOT / 'research/data/japan-r98' / args.source
    render = ROOT / '.runtime/japan-r98-render' / args.source
    python = ROOT / '.venv-yamnet/Scripts/python.exe'
    plotting = ROOT / '.venv/Scripts/python.exe'
    java = ROOT / '.runtime/jre17/jdk-17.0.21.1+2-jre/bin/java.exe'
    classes = ROOT / '.runtime/japan-r98-classes'
    cp = os.pathsep.join(map(str, [classes, ROOT / 'build/classes', ROOT / 'build/lib/flatlaf-3.8.jar']))
    if (publish / 'source-summary.json').exists():
        print('Existing completed R98 source retained; no new inference')
        return
    generation = state / 'generation'
    if not (generation / 'generation.json').exists():
        lease('renew')
        run([java, '-Dfile.encoding=UTF-8', '-cp', cp, 'lab.JapaneseControlRunner', ROOT, environment, music, generation], state / 'new-inference.log')
    generated = read(generation / 'generation.json')
    fresh = ROOT / generated['fresh_result_relative_directory']
    if generated['new_AI_windows'] != source['expected_model_windows'] or not generated['pointers_preserved']:
        raise ValueError('Unexpected source windows or pointer state')
    meta = read(fresh / 'render.json')
    if meta['backend'] != 'YAMNet · original Keras CPU' or meta['environment_sha256'] != source['prepared_sha256'] or meta['music_sha256'] != protocol['music_sha256']:
        raise ValueError('Actual model/input evidence mismatch')
    if not (render / 'fixture.json').exists():
        lease('renew')
        run([java, '-Dfile.encoding=UTF-8', '-cp', cp, 'lab.AdaptiveRenderFixture', ROOT, fresh, environment, music, render], state / 'paired-dsp.log')
    if not read(render / 'fixture.json')['passed']:
        raise ValueError('Paired reconstruction gate failed')
    publish.mkdir(parents=True, exist_ok=True)
    adaptive = render / 'adaptive'
    timeline = read(adaptive / 'hearing-timeline.json')
    frames = source['prepared_frames']
    eligible = [i for i in range((frames + 11024) // 11025) if (i + 1) * 11025 <= frames and any(i * 11025 >= s + 17640 and (i + 1) * 11025 <= e for s, e in timeline['warning_intervals'])]
    case_protocol = publish / 'protocol.json'
    if not case_protocol.exists():
        derived = dict(protocol)
        derived.update(id='japan-adaptive-r98-' + args.source, parent_protocol_sha256=sha(protocol_path), primary_source=dict(environment_sha256=source['prepared_sha256'], music_sha256=protocol['music_sha256'], score_csv_sha256=sha(adaptive / 'scores.csv'), frames=frames, source_group=source['source_group']), source_recordings=1, source_description='one additional Japanese field preview (' + args.source + ')')
        save(case_protocol, derived)
    lease('renew')
    if eligible:
        if not (publish / 'sensitivity/summary.json').exists():
            run([python, ROOT / 'scripts/adaptive_sensitivity.py', adaptive, environment, music, publish / 'sensitivity', '--protocol', case_protocol], state / 'sensitivity.log')
        if not (publish / 'comparison/publication.json').exists():
            run([plotting, ROOT / 'scripts/publish_adaptive_evidence.py', render / 'fixed', adaptive, publish / 'comparison', '--source-caption', args.source + ' field preview timeline (s)', '--source-kind', 'field preview'], state / 'comparison.log')
        if not (publish / 'sensitivity/sensitivity.png').exists():
            run([plotting, ROOT / 'scripts/plot_adaptive_sensitivity.py', publish / 'sensitivity'], state / 'plot.log')
        status = 'complete_with_predeclared_grid'
    else:
        status = 'complete_no_eligible_warning_bins_grid_not_applicable'
    with (fresh / 'scores.csv').open(encoding='utf-8', newline='') as stream:
        rows = list(csv.DictReader(stream))
    for name in ['scores.csv', 'render.json', 'hearing.json', 'hearing-timeline.json', 'hearing-levels.csv']:
        target = publish / ('saved-' + name)
        if not target.exists():
            target.write_bytes((adaptive / name).read_bytes())
    save(publish / 'source-summary.json', dict(complete=True, status=status, source=source, new_AI_audio_windows=generated['new_AI_windows'], unscored_model_warmup='Standard original Keras initialization per process, not an additional source window observation', new_model_processes=1, paired_DSP_new_inference_calls=0, sensitivity_new_inference_calls=0, actual_saved_windows=len(rows), padded_or_out_of_range_contexts=sum(int(r['context_end_frame']) > frames for r in rows), decisions_after_EOF=sum(int(r['decision_frame']) >= frames for r in rows), eligible_bins=len(eligible), warning_intervals=timeline['warning_intervals'], generated_cues=generated['cues'], source_recordings=1, conditions=12 if eligible else 0, cue_pcm_sha256=generated['builtin_cue_pcm_sha256'], pointer_preservation=generated['pointers_preserved'], clean_reference=False, human_event_audit=False, physical_audio_opened=False, microphone_opened=False, human_listening=False, conditional_metrics_if_no_bins=None, score_csv_sha256=sha(fresh / 'scores.csv'), parent_protocol_sha256=sha(protocol_path), execution_sha256=sha(ROOT / 'research/protocols/japan-r98-execution.json')))
    print(json.dumps({'source': args.source, 'complete': True, 'new_audio_windows': generated['new_AI_windows'], 'eligible_bins': len(eligible), 'status': status}))


if __name__ == '__main__':
    main()
