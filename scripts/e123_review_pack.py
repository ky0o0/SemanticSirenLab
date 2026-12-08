"""Prepare two E123 local listening rows per source using the E121 file-mode convention."""
import csv
import io
import json
import math
from pathlib import Path
from e121_review_pack import ROOT, RATE, HOP, WINDOW, INDICES, Yamnet, classifier_range, exclusive, np, resample_poly, sf, sha

def main():
    protocol = ROOT/"research/protocols/e123-review-pack-dec10.json"
    digest = sha(protocol)
    if digest != protocol.with_suffix(".sha256").read_text().split()[0]:
        raise ValueError("Review specification changed")
    for name, expected in json.loads(protocol.read_bytes())["inputs_sha256"].items():
        if sha(ROOT/name) != expected:
            raise ValueError("Review input changed: "+name)
    sources=json.loads((ROOT/"research/data/japan-candidates-e123/sources.json").read_bytes())["clips"]
    assert len(sources)==2
    out=ROOT/".runtime/e123-review-pack"
    (out/"audio").mkdir(exist_ok=True,parents=True)
    manifest, reviews=[],[]
    model=None
    for i, s in enumerate(sources,1):
        src=ROOT/s["file"]
        assert sha(src)==s["sha256"]
        rel=f"audio/{i:02}.mp3"
        exclusive(out/rel,src.read_bytes())
        path=out/f"scores-{i:02}.json"
        if path.exists():
            score=json.loads(path.read_bytes())
            assert score["protocol"]==digest and score["sha256"]==sha(src)
        else:
            audio,rate=sf.read(src,dtype="float32",always_2d=True)
            g=math.gcd(rate,RATE)
            pcm,scale=classifier_range(resample_poly(audio.mean(axis=1),RATE//g,rate//g).astype(np.float32))
            count=max(1,math.ceil(max(0,len(pcm)-WINDOW)/HOP)+1)
            if model is None:
                model=Yamnet()
            frames=[]
            for j in range(count):
                window=pcm[j*HOP:j*HOP+WINDOW]
                pred=model.scores(np.pad(window,(0,WINDOW-len(window))))
                frames.append({k:float(pred[INDICES[k]]) for k in ("siren","car_horn")})
            score=dict(protocol=digest,sha256=sha(src),frames=frames,scale=float(scale))
            exclusive(path,(json.dumps(score,indent=2)+"\n").encode())
        for target in ("siren","car_horn"):
            values=[a[target] for a in score["frames"]]
            assert values and all(0<=v<=1 for v in values)
            r=dict(clip_id=s["clip_id"],source_group=s["source_group"],source_sha256=s["sha256"],target=target,status="pending",
                   present="",coverage="",reviewer="",reviewed_utc="",protocol="e123-review-dec10")
            reviews.append(dict(**r,audio=rel,number=i,seconds=s["seconds"]))
            manifest.append(dict(**r,file=rel,seconds=s["seconds"],source_url=s["source_url"],author=s["author"],
                                 license=s["license"],license_url=s["license_url"],window_count=len(values),peak=max(values),mean=sum(values)/len(values)))
    buf=io.StringIO(newline="")
    w=csv.DictWriter(buf,fieldnames=list(manifest[0]),lineterminator="\n")
    w.writeheader()
    w.writerows(manifest)
    exclusive(out/"sources-and-scores.csv",buf.getvalue().encode("utf-8-sig"))
    template=(ROOT/"scripts/e121_review_sheet.html").read_text("utf8").replace("E121","E123").replace(" / 54 "," / 4 ")
    template=template.replace("导出格式与 review_gate_e121.py 兼容。","此表使用 E123 的录音编号。")
    exclusive(out/"review.html",template.replace("__REVIEW_ROWS__",json.dumps(reviews,ensure_ascii=True).replace("<","\\u003c")).encode())
    print("2 local candidate previews, 4 pending rows, separate score file.")

if __name__=="__main__":
    main()
