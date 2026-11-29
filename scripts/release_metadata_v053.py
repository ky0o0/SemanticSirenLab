"""Freeze this tested workspace stage; export only the explicitly known public fixture.

This is deliberately not a generic exporter for user-imported sound classifications.
Run after the recorded CUA flow, with its actual JAR hashes and source fixture guard.
"""
import csv, hashlib, json, shutil, zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURE_SHA = '0bb6782b0bc6719614ade99313508a0135905351cdde35e3d27649ef106f87db'
A67_SHA = 'a67dd9e917839d273dadee45bb66171cbecfe4c52e20455b888312479c9ee4b5'
FINAL_SHA = '9bf21804193622239cba902b798c250524be174ce66044c5e37e95590bb7d389'

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path): return json.loads(path.read_text(encoding='utf-8-sig'))
def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')

def main():
    fixture=ROOT/'samples/detection-v05/artificial-siren-then-silence.wav'
    before=ROOT/'.runtime/development/workspace-a67-tested.jar'
    final=ROOT/'build/SemanticSirenLab.jar'
    assert sha(fixture)==FIXTURE_SHA and sha(before)==A67_SHA and sha(final)==FINAL_SHA
    proof=ROOT/'research/verification/detection-v053'
    with zipfile.ZipFile(before) as a, zipfile.ZipFile(final) as b:
        names=[n for n in a.namelist() if n.endswith('.class')]
        assert set(names)=={n for n in b.namelist() if n.endswith('.class')}
        assert all(int.from_bytes(b.read(n)[6:8],'big')==61 for n in names)
        changed=[n for n in names if a.read(n)!=b.read(n)]
    assert changed and all(n.startswith('lab/DetectionRecordsPanel') or n=='lab/RecordedAudioView$SnapshotPlot.class' for n in changed)
    write(proof/'display-successor.json',dict(inference_cua_jar_sha256=A67_SHA,final_jar_sha256=FINAL_SHA,
        all_other_class_bytes_identical=True,changed_classes=changed,class_count=len(names),class_major=61,
        reason='Left-align record rows and move FFT caption above graph; no model, engine, DSP or warning state change',
        final_visible_layout_checked=True,final_model_experiment_repeated=False))
    # The source SHA, metadata and exact GUI-selected timestamp are mandatory guards.
    source=ROOT/'experiments/detection/2026-11-29T00-32-34.864252200Z'
    summary=read(source/'summary.json')
    assert summary['source_file_sha256']==FIXTURE_SHA and summary['complete'] and summary['observed_score_rows']==49
    assert not summary['physical_microphone_opened'] and not summary['input_audio_played']
    target=ROOT/'research/data/workspace-cua-v053'
    target.mkdir(parents=True, exist_ok=True)
    for name in ('scores.csv','input-clock.csv','summary.json','runtime.json','delivery.json'):
        content=(source/name).read_bytes()
        assert b'C:\\Users\\' not in content and b'c:/users/' not in content.lower()
        (target/name).write_bytes(content)
    export=ROOT.parent/'parameter-replay-v0.5.3.csv'
    meta=read(export.with_suffix('.csv.json'))
    assert meta['source_csv_sha256']==sha(source/'scores.csv') and meta['settings']['siren_threshold']==.45
    assert meta['windows']==49 and not meta['physical_audio_opened']
    shutil.copyfile(export,target/'parameter-replay.csv')
    write(target/'parameter-replay.csv.json',meta)
    # Extract only actual JSON, excluding progress lines containing local private paths.
    raw=(ROOT/'.runtime/development/keras-selftest-final-v053.txt').read_text(encoding='utf-8-sig')
    tested=json.loads(raw[raw.index('{'):])
    assert tested['passed'] and tested['checks']==22 and tested['input_unchanged']
    write(proof/'keras-final-selftest.json',tested)
    outcomes={}
    for mode in ('fresh','stale'):
        log=ROOT/f'.runtime/development/eof-{mode}-final-v053.txt'
        outcome=log.read_text(encoding='utf-8-sig').strip()
        assert outcome.startswith('PASS ') and 'playback=0' in outcome
        outcomes[mode]=dict(observed_stdout=outcome,private_log_sha256=sha(log))
    write(proof/'eof-final-checks.json',dict(passed=True,jar_sha256=A67_SHA,java_runtime='17.0.21.1+2',
        outcomes=outcomes,source_test='tests/java/DetectionEofTest.java',physical_output_opened=False))
    captures=ROOT/'research/screenshots-v053'
    screenshots={p.name:sha(p) for p in sorted(captures.glob('workspace-*.jpg'))}
    assert len(screenshots)>=12
    write(proof/'visible-workspace-cua.json',dict(actual_visible_gui=True,java_runtime='17.0.21.1+2',
        measured_jar_sha256=A67_SHA,display_successor_jar_sha256=FINAL_SHA,source_fixture_sha256=FIXTURE_SHA,
        measured_run='research/data/workspace-cua-v053',physical_microphone_opened=False,physical_output_opened=False,
        observed=['Test import, waveform and actual 6.082s FFT snapshot',
            'Live recorded-file model detection with silent music PCM factor0.500 then1.000',
            'Two GUI runs of same fixture for screen observation; not independent research samples',
            'Two accumulated cue requests, played0; EOF restored and skipped0',
            'Experiment threshold0.45 replay, CSV+scope JSON saved, Live stays0.35',
            'Results loaded actual49-row measured history',
            'Final display successor Test/Experiment/Results and default silent Live visible',
            'Both windows closed normally; own windows absent after close'],
        screenshots_sha256=screenshots,screenshot_privacy_review='Only reviewed main App windows and known licensed artificial fixture; file dialogs not saved',
        resize_note='A border drag did not change dimensions; do not claim native resize verification from this attempt',
        limitations='No human listening, external music playback, real microphone/headphones, acoustic or fresh ThinkPad validation'))
    sources=sorted([*ROOT.glob('backend/*.py'),*ROOT.glob('java/src/lab/*.java'),*ROOT.glob('native/*.cs'),ROOT/'scripts/audio_sessions.ps1',ROOT/'config/locales.json'])
    digests={p.relative_to(ROOT).as_posix():sha(p) for p in sources}
    fingerprint=hashlib.sha256('\n'.join(n+'\0'+d for n,d in digests.items()).encode()).hexdigest()
    write(ROOT/'RELEASE_SOURCE.json',dict(version='0.5.3-workspace-stage',development_in_progress=True,
        generated_utc=datetime.now(timezone.utc).isoformat(),runtime_source_sha256=digests,
        runtime_fingerprint_sha256=fingerprint,fingerprint_scheme='SHA256 of newline-joined sorted relative-path + NUL + lowercase-SHA256',
        latest_jar_sha256=FINAL_SHA,java_class_major=61,class_count=len(names),
        verification='research/verification/detection-v053/visible-workspace-cua.json',
        frozen_60min_jar_sha256='1306dcb78fd254c6a8da60342daf6b0b1e3ca692ace13c53633365fe0b79f870',
        scope='Four-page detector workspace; unchanged default Keras, optional validated original Float LiteRT; historical39.pt extraction retained',
        physical_audio_verified=False,human_listening_performed=False,
        source_and_backup_commits='External DELIVERY_CHECK-v0.5.3-workspace.json; packaging snapshot does not include later development'))
    print(json.dumps(dict(passed=True,final_jar_sha256=FINAL_SHA,changed_display_classes=len(changed),
        screenshots=len(screenshots),fixture_score_rows=49,runtime_sources=len(sources))))

if __name__=='__main__':main()
