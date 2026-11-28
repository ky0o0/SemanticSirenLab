"""真实录音离线验证；不播放音频。保存逐块原始测量，避免编造声学延迟。"""
import argparse
import csv
import hashlib
import json
import platform
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import psutil
import soundfile as sf
import torch
from scipy.signal import resample_poly
from math import gcd
from model import Extractor, ROOT, RATE, BLOCK, CONTEXT


def read_audio(path):
    x, sr = sf.read(path, dtype="float32", always_2d=True)
    if x.shape[1] not in (1, 2) or not len(x) or not np.isfinite(x).all():
        raise ValueError("Only finite mono/stereo audio is supported")
    if sr != RATE:
        g = gcd(sr, RATE)
        x = resample_poly(x, RATE//g, sr//g).astype(np.float32)
    return x, sr


def measure(model, x, directory, case):
    directory.mkdir(parents=True, exist_ok=True)
    sf.write(directory / "input.wav", x, RATE, subtype="FLOAT")
    n = len(x)
    pad = np.pad(x, ((CONTEXT, (-n) % BLOCK + CONTEXT), (0, 0)))
    model.reset()
    rows, output = [], []
    proc = psutil.Process()
    start_cpu, start = time.process_time(), time.perf_counter()
    with (directory / "blocks.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["block", "model_predict_ms", "deadline_ms", "rss_bytes"])
        for i, s in enumerate(range(0, n, BLOCK)):
            t = time.perf_counter()
            y = model.step(pad[s:s+BLOCK+2*CONTEXT])
            elapsed = (time.perf_counter()-t)*1000
            output.append(y)
            rows.append(elapsed)
            writer.writerow([i, elapsed, BLOCK/RATE*1000, proc.memory_info().rss])
    cpu_seconds = time.process_time()-start_cpu
    wall = time.perf_counter()-start
    y = np.concatenate(output)[:n]
    sf.write(directory / "output.wav", y, RATE, subtype="FLOAT")
    stats = dict(case=case, samples=n, seconds=n/RATE, channels=2,
                 block_frames=BLOCK, lookahead_frames=CONTEXT,
                 inference_mean_ms=float(np.mean(rows)), inference_p95_ms=float(np.percentile(rows,95)),
                 inference_max_ms=float(np.max(rows)), deadline_misses=int(np.sum(np.array(rows)>BLOCK/RATE*1000)),
                 blocks=len(rows), offline_wall_seconds=wall, cpu_seconds=cpu_seconds,
                 process_cpu_percent_one_core=cpu_seconds/wall*100,
                 rss_bytes=proc.memory_info().rss,
                 input_rms=float(np.sqrt(np.mean(x*x))), output_rms=float(np.sqrt(np.mean(y*y))),
                 output_peak=float(np.max(np.abs(y))),
                 acoustic_e2e_ms=None, detection_rate=None, false_positive_rate=None,
                 note="RMS is not detection accuracy. No isolated ground truth; no separation quality score.")
    (directory / "summary.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    return stats


def main():
    p = argparse.ArgumentParser()
    p.add_argument("input", type=Path)
    p.add_argument("--target", default="siren")
    p.add_argument("--threads", type=int, default=2)
    p.add_argument("--output", type=Path)
    args = p.parse_args()
    out = args.output or ROOT / "experiments" / datetime.now().strftime("%Y%m%d-%H%M%S")
    out.mkdir(parents=True, exist_ok=True)
    x, original_rate = read_audio(args.input)
    channels = x.shape[1]
    stereo = np.repeat(x, 2, axis=1) if channels == 1 else x
    model = Extractor(args.target, args.threads)
    # warm-up 单独记录，不掩盖冷启动时间。
    t = time.perf_counter()
    model.step(np.zeros((480,2),np.float32))
    warmup_ms = (time.perf_counter()-t)*1000
    cases = [measure(model, stereo, out / "original_channels", "mono duplicated" if channels==1 else "stereo (not verified binaural)")]
    if channels == 2:
        mono = np.repeat(np.mean(x, axis=1, keepdims=True), 2, axis=1)
        cases.append(measure(model, mono, out / "mono_duplicated", "stereo downmix then mono duplicated"))
    # 用同一网络 forward 对齐流式：整段长度严格为 416 的整数倍。
    test = stereo[:BLOCK*16]
    test = np.pad(test, ((0, (-len(test)) % BLOCK), (0,0)))
    streamed = model.audio(test)
    with torch.inference_mode():
        whole = model.model({"mixture": torch.from_numpy(np.ascontiguousarray(test.T)).unsqueeze(0),
                             "label_vector": model.label})["x"][0].T.numpy()
    max_error = float(np.max(np.abs(streamed-whole)))
    if max_error > 1e-4:
        raise RuntimeError(f"Streaming equivalence failed: {max_error}")
    result = dict(timestamp_utc=datetime.now(timezone.utc).isoformat(), torch=torch.__version__,
                  python=platform.python_version(), platform=platform.platform(), threads=args.threads,
                  input_file=str(args.input.resolve()), input_sha256=hashlib.sha256(args.input.read_bytes()).hexdigest(),
                  original_rate=original_rate, original_channels=channels, target=args.target,
                  warmup_ms=warmup_ms, stream_vs_whole_max_abs_error=max_error, cases=cases)
    (out / "validation.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps(result,indent=2))


if __name__ == "__main__":
    main()
