"""Bounded, local runtime provenance; never loads a model or opens audio devices."""
import hashlib
import importlib.metadata as md
import json
import os
import platform
import sys
from pathlib import Path


def identity():
    import soundfile
    packages = ['numpy', 'scipy', 'soundfile', 'psutil', 'cffi']
    packages += (['ai-edge-litert'] if sys.argv[1] == 'litert-float' else
                 ['tensorflow-cpu', 'keras', 'tensorflow-intel', 'h5py'])
    result = {'python': sys.version, 'machine': platform.machine(),
              'system': platform.system(), 'sndfile': soundfile.__libsndfile_version__,
              'executable_sha256': hashlib.sha256(Path(sys.executable).read_bytes()).hexdigest()}
    for package in packages:
        try:
            dist = md.distribution(package)
        except md.PackageNotFoundError:
            result[package] = None
            continue
        result[package] = {'version': dist.version, 'metadata': {
            name: hashlib.sha256((dist.read_text(name) or '').replace('\r\n', '\n').encode()).hexdigest()
            for name in ['METADATA', 'WHEEL', 'RECORD']}}
    # Explicit thread configuration in the model takes priority; inherited native
    # library flags can still affect numerical execution and belong in the key.
    result['native_environment'] = {name: os.environ.get(name) for name in
        ['OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS',
         'TF_ENABLE_ONEDNN_OPTS', 'TF_NUM_INTRAOP_THREADS', 'TF_NUM_INTEROP_THREADS']}
    return result


if __name__ == '__main__':
    if len(sys.argv) != 2 or sys.argv[1] not in ('tensorflow', 'litert-float'):
        raise ValueError('Explicit supported backend required')
    print(json.dumps(identity(), sort_keys=True, separators=(',', ':'), allow_nan=False))
