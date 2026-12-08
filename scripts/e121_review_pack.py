"""Assemble the private, offline E121 listening sheet and separate score manifest."""
import csv
import hashlib
import io
import json
import math
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/".runtime/e121-review-pack"
SOURCES = ROOT/"research/data/review-e121"
sys.path.insert(0,str(ROOT/"backend"))
from yamnet_backend import Yamnet, RATE, HOP, WINDOW, INDICES, sf, np, resample_poly
from preprocessing import classifier_range
from review_gate_e121 import audit


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def exclusive(path, data):
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError("Existing material differs: "+path.name)
    else:
        with path.open("xb") as f:
            f.write(data)


def main():
    sources=json.loads((SOURCES/"sources.json").read_bytes())
    with (SOURCES/"reviews-PENDING.csv").open(encoding="utf-8-sig",newline="") as f:
        reviews=list(csv.DictReader(f))
    assert audit(sources,reviews)["pending_rows"]==54
    audio_dir=OUT/"audio"
    audio_dir.mkdir(parents=True,exist_ok=True)
    ingest={}
    manifest=[]
    model=None
    for i,s in enumerate(sources,1):
        clip=s["clip_id"]
        src=ROOT/s["local_audio"]
        assert sha(src)==s["sha256"]
        dst=audio_dir/(f"{i:02d}"+src.suffix.lower())
        if not dst.exists():
            with src.open("rb") as original,dst.open("xb") as local:
                shutil.copyfileobj(original,local)
        assert sha(dst)==s["sha256"]
        ingest[clip]=dict(audio=dst.relative_to(OUT).as_posix(),number=i,seconds=s["seconds"])
        score_file=OUT/(f"scores-{i:02d}.json")
        binding=dict(original_sha256=s["sha256"], model_manifest_sha256=sha(ROOT/"vendor/yamnet-manifest.json"),
                     backend_sha256=sha(ROOT/"backend/yamnet_backend.py"),preprocessing_sha256=sha(ROOT/"backend/preprocessing.py"))
        if score_file.exists():
            scores=json.loads(score_file.read_bytes())
            assert scores["binding"]==binding
        else:
            audio,rate=sf.read(src,dtype="float32",always_2d=True)
            g=math.gcd(rate,RATE)
            mono,scale=classifier_range(resample_poly(audio.mean(axis=1),RATE//g,rate//g).astype(np.float32))
            count=max(1,math.ceil(max(0,len(mono)-WINDOW)/HOP)+1)
            frames=[]
            if model is None:
                model=Yamnet()
            for j in range(count):
                chunk=mono[j*HOP:j*HOP+WINDOW]
                scores=model.scores(np.pad(chunk,(0,WINDOW-len(chunk))))
                frames.append({k:float(scores[INDICES[k]]) for k in ("siren","car_horn")})
            scores=dict(binding=binding,scale=scale,frames=frames)
            exclusive(score_file,(json.dumps(scores,indent=2)+"\n").encode())
        for target in ("siren","car_horn"):
            vals=[row[target] for row in scores["frames"]]
            manifest.append(dict(clip_id=clip,source_group=s["source_group"],file=ingest[clip]["audio"],
                                 source_url=s["source_url"],license=s["license"],source_sha256=s["sha256"],
                                 seconds=s["seconds"],target=target,window_count=len(vals),peak=max(vals),
                                 mean=sum(vals)/len(vals),status="pending"))
    buf=io.StringIO(newline="")
    w=csv.DictWriter(buf,fieldnames=manifest[0],lineterminator="\n")
    w.writeheader()
    w.writerows(manifest)
    exclusive(OUT/"sources-and-scores.csv",buf.getvalue().encode("utf-8-sig"))
    template=(ROOT/"scripts/e121_review_sheet.html").read_text("utf8")
    payload=json.dumps([dict(**r,**ingest[r["clip_id"]]) for r in reviews],ensure_ascii=True).replace("<","\\u003c")
    exclusive(OUT/"review.html",template.replace("__REVIEW_ROWS__",payload).encode("utf8"))
    print("27 original-byte-verified audio files; 54 blank decisions; separate score manifest.")


if __name__=="__main__":
    main()
