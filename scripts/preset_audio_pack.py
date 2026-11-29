"""Offline allowlisted preset transfer. No microphone, playback, network or user music."""
import argparse
import hashlib
import json
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
CATALOG = 'config/preset-audio.json'


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(65536), b''):
            h.update(block)
    return h.hexdigest()


def registered(root):
    catalog = json.loads((root / CATALOG).read_text(encoding='utf-8'))
    entries = catalog['entries']
    names = set()
    for entry in entries:
        name = entry['file']
        relative = PurePosixPath(name)
        if (relative.is_absolute() or not name.startswith('samples/') or
                '..' in relative.parts or '\\' in name or ':' in name or name in names):
            raise ValueError('Invalid or duplicate preset path')
        names.add(name)
        path = root / name
        if not path.resolve().is_relative_to((root / 'samples').resolve()):
            raise ValueError('Preset path escaped samples')
        if len(entry['sha256']) != 64:
            raise ValueError('Invalid digest')
    return entries


def pack(root, output):
    entries = registered(root)
    # Validate everything before creating the archive; never sweep a directory.
    for entry in entries:
        if digest(root / entry['file']) != entry['sha256']:
            raise ValueError('Missing or changed preset: ' + entry['id'])
    if output.exists():
        raise FileExistsError('Preserve earlier audio pack; choose a new output')
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, 'x', zipfile.ZIP_DEFLATED) as archive:
        archive.write(root / CATALOG, CATALOG)
        for entry in entries:
            archive.write(root / entry['file'], entry['file'])
        archive.writestr('PRESET_ATTRIBUTION.json', json.dumps(entries, ensure_ascii=False, indent=2))
        archive.writestr('PRESET_README.txt',
            'Offline noncommercial indoor research presets. Attribution, original URLs and licenses: '
            'PRESET_ATTRIBUTION.json. Mixtures are artificial, not independent recordings. '
            'No reviewed event ground truth or accuracy guarantee. No downloaded music, '
            'microphone recordings, models or credentials are included. Restore with '
            'scripts/preset_audio_pack.py restore PACK.zip from the installed project.\n')
    with zipfile.ZipFile(output) as archive:
        if archive.testzip() is not None:
            raise ValueError('Preset pack CRC verification failed')
    return dict(action='pack', files=len(entries), sha256=digest(output), bytes=output.stat().st_size)


def restore(root, source):
    entries = registered(root)
    expected = {e['file']: e for e in entries}
    missing = []
    unchanged = 0
    # Check the WHOLE archive and existing targets before any destination writes.
    with zipfile.ZipFile(source) as archive:
        names = archive.namelist()
        allowed = set(expected) | {CATALOG, 'PRESET_ATTRIBUTION.json', 'PRESET_README.txt'}
        if len(names) != len(set(names)) or set(names) != allowed:
            raise ValueError('Archive members do not match the installed catalog')
        if sum(info.file_size for info in archive.infolist()) > 100_000_000:
            raise ValueError('Preset pack too large')
        for name, entry in expected.items():
            content = archive.read(name)  # ZIP CRC is verified on reading.
            if hashlib.sha256(content).hexdigest() != entry['sha256']:
                raise ValueError('Archive digest mismatch: ' + entry['id'])
            target = root / name
            if target.exists():
                if not target.is_file() or digest(target) != entry['sha256']:
                    raise FileExistsError('Existing changed file preserved: ' + entry['id'])
                unchanged += 1
            else:
                missing.append(name)
        for name in missing:
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            # Exclusive creation also prevents a concurrent overwrite.
            # Interrupted partial files are preserved and diagnosed by the next hash
            # gate; never remove or overwrite an existing destination implicitly.
            with target.open('xb') as output:
                output.write(archive.read(name))
    return dict(action='restore', restored=len(missing), identical_skipped=unchanged,
                changed_files_overwritten=0, network_used=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['pack', 'restore'])
    parser.add_argument('archive', type=Path)
    args = parser.parse_args()
    result = pack(ROOT, args.archive) if args.action == 'pack' else restore(ROOT, args.archive)
    print(json.dumps(result))


if __name__ == '__main__':
    main()
