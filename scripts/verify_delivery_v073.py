"""Verify this immutable0.7.3 candidate, without model inference or playback.

GUI proof is recorded separately after actual native first-start observation.
The resulting external manifest does not rewrite its own archive snapshots.
"""
import argparse
import hashlib
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from release_check import inspect

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_JAR = 'c6712c0690da6d57b96ab9af17099f48a6c12306727429fc509703758baf23e2'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source-freeze', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError('Keep previous delivery manifest')
    parent = ROOT.parent
    image = (parent/'SemanticSirenLab-portable-v0.7.3'/'SemanticSirenLab').resolve()
    source, data, native = [parent/name for name in ['SemanticSirenLab-source-v0.7.3.zip', 'SemanticSirenLab-data-v0.7.3.zip', 'SemanticSirenLab-native-v0.7.3.zip']]
    matched = 0
    artifacts = []
    for role, file in [('source', source), ('data', data), ('native', native)]:
        with zipfile.ZipFile(file) as archive:
            assert archive.testzip() is None
            names = archive.namelist()
            assert len(names) == len(set(names))
            for name in names:
                content = archive.read(name)
                issues = inspect(name, content)
                if role == 'native' and name == 'SemanticSirenLab-portable/runtime/lib/modules' and content[:4] == bytes.fromhex('dadafeca'):
                    issues = [i for i in issues if i['issue'] != 'unexpected large file']
                assert not issues, issues
                assert 'organizer-key' not in name and not name.endswith('-verification.json') or '/audition-d103/' not in name
                if role == 'source':
                    relative = name.removeprefix('SemanticSirenLab/')
                    assert relative != name and not Path(relative).is_absolute() and '..' not in Path(relative).parts
                    counterpart = (image/'app'/relative).resolve()
                    assert counterpart.is_relative_to((image/'app').resolve()) and counterpart.read_bytes() == content, relative
                    matched += 1
            if role == 'data':
                required = [
                    'docs/ADAPTIVE_SENSITIVITY_R94_ZH.md','docs/JAPAN_ADAPTIVE_R95_ZH.md',
                    'docs/JAPAN_ADAPTIVE_R98_ZH.md','docs/CAUSAL_ABLATION_R100_ZH.md','docs/BOUNDARY_SENSITIVITY_R101_ZH.md',
                    'docs/READABLE_RESEARCH_D102_ZH.md','docs/AUDITION_PREPARATION_D103_ZH.md',
                    'research/protocols/causal-ablation-r100.json','research/protocols/boundary-sensitivity-r101.json',
                    'research/protocols/audition-export-d103.json','scripts/report_japan_control_r98.py',
                    'scripts/restore_saved_score_bytes.py','scripts/report_causal_r100.py','scripts/report_boundary_r101.py']
                assert all('SemanticSirenLab/'+n in names for n in required)
                assert all('SemanticSirenLab/'+p.relative_to(ROOT).as_posix() in names for p in (ROOT/'research/protocols').glob('*.json'))
        artifacts.append(dict(file=file.name, role=role, bytes=file.stat().st_size, sha256=sha(file), CRC_verified=True, privacy_audit_passed=True))
    assert sha(ROOT/'build/SemanticSirenLab.jar') == sha(image/'app/SemanticSirenLab.jar') == EXPECTED_JAR
    with zipfile.ZipFile(image/'app/SemanticSirenLab.jar') as jar:
        classes = [n for n in jar.namelist() if n.endswith('.class')]
        assert len(classes) == 133 and all(int.from_bytes(jar.read(n)[6:8], 'big') == 61 for n in classes)
    gui = json.loads((ROOT/'research/verification/delivery-v073/native-first-start.json').read_text(encoding='utf-8'))
    assert gui['actual_visible_GUI'] and gui['normal_close'] and gui['no_autoplay']
    assert gui['physical_output_default_allowed'] and not gui['mute_default_selected']
    assert not gui['physical_audio_opened'] and not gui['microphone_opened'] and gui['new_AI_calls'] == 0
    result = dict(version='0.7.3', passed=True, verified_utc=datetime.now(timezone.utc).isoformat(),
        source_freeze_commit=args.source_freeze, artifacts=artifacts, source_native_matching_files=matched,
        tested_jar_sha256=EXPECTED_JAR, class_count=133, java_class_major=61, native_runtime_java=25,
        data_archive_current_methods_and_protocols_covered=True, native_first_start=gui,
        private_listening_audio_and_mapping_not_bundled=True, old_deliveries_preserved=True,
        reused_preset_audio=dict(file='SemanticSirenLab-preset-audio-v0.7.0-14-scenes.zip',
            sha256='cb03b6b503a2fafe1ee39dde3fb3d352738969f6e66a890e8c30c1ce9125076d'),
        limits=['No clean ThinkPad test or new AI/long-soak repetition', 'No physical microphone/headphone/playback or human listening validation',
            'First setup still must recreate Python/model; public Java runtime only is bundled',
            'The artifact freeze precedes this external validation report; later Git documentation does not change old ZIP bytes'])
    with args.output.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(result, stream, indent=2)
        stream.write('\n')
    print(json.dumps(dict(passed=True, artifacts=3, matching_source_files=matched, jar_sha256=EXPECTED_JAR)))


if __name__ == '__main__':
    main()
