"""Diagnose the frozen E131 range rejection. No model, fitting or test audio."""
import csv
import hashlib
import io
import json
import math
from pathlib import Path

import numpy as np
import scipy
import soundfile as sf
from scipy.signal import resample_poly

ROOT = Path(__file__).resolve().parents[1]
METHOD = ROOT / "research/protocols/yamnet-embedding-transfer-e131.json"
OUTPUT = ROOT / "research/verification/yamnet-embedding-transfer-e131"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, data):
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError("Preserve different previous evidence")
    else:
        with path.open("xb") as stream:
            stream.write(data)


def main():
    method = json.loads(METHOD.read_bytes())
    gain = np.float32(method["hyperparameters"]["fixed_audio_gain"])
    rows = []
    for role, expected in (("train",180),("validation",36)):
        manifest = ROOT / "research/data/us8k-transfer-data-e130" / (role+"-assets.json")
        assets = json.loads(manifest.read_bytes())
        proof = json.loads((ROOT/"research/verification/us8k-transfer-data-e130"/f"identity-train180-val36.json").read_bytes())
        if len(assets) != expected or proof["roles"][role]["manifest_sha256"] != sha(manifest):
            raise ValueError("Role manifest not verified")
        for asset in assets:
            path = ROOT / ".runtime/us8k-e130" / role / asset["filename"]
            if sha(path) != asset["sha256"]:
                raise ValueError("Original changed")
            wave,rate = sf.read(path,dtype="float32",always_2d=True)
            mono = wave.mean(axis=1,dtype=np.float32)
            g = math.gcd(rate,16000)
            resampled = resample_poly(mono,16000//g,rate//g).astype(np.float32)
            scaled = resampled*gain
            if not np.isfinite(scaled).all():
                raise ValueError("Non-finite PCM")
            peak = int(np.argmax(np.abs(scaled)))
            rows.append(dict(role=role,filename=path.name,original_sha256=asset["sha256"],rate=rate,
                             channels=wave.shape[1],source_peak=float(np.abs(wave).max()),mono_peak=float(np.abs(mono).max()),
                             resampled_peak=float(np.abs(resampled).max()),scaled_peak=float(abs(scaled[peak])),
                             peak_sample_16k=peak,exceedances=int(np.sum(np.abs(scaled)>1.00001)),
                             scaled_sha256=hashlib.sha256(scaled.tobytes()).hexdigest()))
    buf=io.StringIO(newline="")
    writer=csv.DictWriter(buf,rows[0].keys(),lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    raw=buf.getvalue().encode()
    failed=[r for r in rows if r["exceedances"]]
    if not failed:
        raise ValueError("Reported failure was not reproduced")
    result=dict(method_sha256=sha(METHOD),diagnostic_sha256=sha(Path(__file__)),table_sha256=hashlib.sha256(raw).hexdigest(),
                frozen_gain=float(gain),guard_limit=1.00001,failed_files=len(failed),first_failure=failed[0],
                max_scaled_peak=max(r["scaled_peak"] for r in rows),failed_by_role={role:sum(r["role"]==role for r in failed) for role in ("train","validation")},
                examined_files=len(rows),samples_over_limit=sum(r["exceedances"] for r in failed),
                numpy=np.__version__,scipy=scipy.__version__,soundfile=sf.__version__,test_audio_accessed=False,model_calls=0,
                extractor_exit=1,extractor_error="ValueError: Fixed input-range preflight failed; no clipping/drop")
    save(OUTPUT/"range-rejection-216.csv",raw)
    save(OUTPUT/"range-rejection-216.json",(json.dumps(result,indent=2)+"\n").encode())
    print(json.dumps(result))


if __name__ == "__main__":
    main()
