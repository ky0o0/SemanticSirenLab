"""Read-only checks of protocol identities, anchored inputs and model assets. Run at project root."""
import csv
import hashlib
import json
import re
import subprocess
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

def git(*args):
    return subprocess.check_output(["git", *args])

def sha(data):
    return hashlib.sha256(data).hexdigest()

def sealed(name):
    name = name.lower()
    return any(s in name for s in ("heldout", "held-out", "posthoc", "post-hoc", "test-release", "e132", "us8k-transfer-data-e130/")) and not name.startswith("research/protocols/")

@lru_cache(None)
def digests(name):
    data = Path(name).read_bytes()
    out = {"bytes": sha(data)}
    if b"\0" not in data and len(data) < 20_000_000:
        lf = data.replace(b"\r\n", b"\n")
        out["LF"] = sha(lf)
        out["CRLF"] = sha(lf.replace(b"\n", b"\r\n"))
        if name.endswith(".json"):
            obj = json.loads(data.decode("utf-8-sig"))
            out["canonical-json"] = sha(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode())
    return out

def leaves(obj, trail=()):
    if isinstance(obj, dict):
        for key, value in obj.items():
            if isinstance(value, str) and re.fullmatch("[0-9a-fA-F]{64}", value):
                yield trail+(key,), value.lower(), obj
            else:
                yield from leaves(value, trail+(key,))
    elif isinstance(obj, list):
        for i, item in enumerate(obj):
            if isinstance(item,str) and re.fullmatch("[a-fA-F0-9]{64}",item):
                yield trail+(str(i),), item.lower(), {}
            else:
                yield from leaves(item, trail+(str(i),))

@lru_cache(None)
def git_versions(link):
    pins = {}
    for rev in git("log","--format=%H","--",link).decode().splitlines():
        proc = subprocess.run(["git","show",rev+":"+link],capture_output=True)
        if proc.returncode==0:
            raw=proc.stdout
            lf=raw.replace(b"\r\n",b"\n")
            for version in (raw,lf,lf.replace(b"\n",b"\r\n")):
                pins.setdefault(sha(version),rev[:12])
    return pins

def main():
    names = git("ls-files","--cached","--others","--exclude-standard","-z").decode().split("\0")[:-1]
    protocols = sorted(Path("research/protocols").glob("*.json"))
    protocols += sorted(Path(n) for n in names if not sealed(n) and "source-snapshots" not in n and
                        (n.endswith("/protocol.json") or n.lower().endswith(("experiment_protocol.md","label_protocol.md","review_protocol_v052.md"))))
    archived = [Path(n) for n in names if n.startswith("research/source-snapshots/") and n.endswith(".json") and "protocol" in n.lower()]
    protocols += archived
    manifests = [p for p in names if p.endswith(("yamnet-manifest.json","efficientat-research.json","litert-runtime-manifest.json"))]
    manifests += ["vendor/manifest.json",".runtime/models/yamnet-h5-float.json"]
    paths = protocols + [Path(p) for p in sorted(set(manifests))]
    snapshots = defaultdict(list)
    for n in names:
        if n.startswith("research/source-snapshots/") and not sealed(n):
            snapshots[n.rsplit("/",1)[-1].split("__")[-1]].append(n)
    mapping = dict(checkpoint_sha256="vendor/SemanticHearing/experiments/dc_waveformer/39.pt",
                   speechbrain_wheel_sha256=".runtime/speechbrain-0.5.14-py3-none-any.whl",
                   positional_source_sha256="vendor/speechbrain/Transformer.py",
                   source_archive_sha256=".runtime/official-source.zip",source_h5_sha256="vendor/yamnet/yamnet.h5")
    identities={}
    for known in paths:
        for mode, value in digests(known.as_posix()).items():
            identities.setdefault(value,(known.as_posix(),mode))
    rows = []
    for p in paths:
        n = p.as_posix()
        expected = p.with_suffix(".sha256")
        if expected.is_file():
            recorded = expected.read_text().strip().split()[0]
            rows.append((n,"document/sidecar",n,recorded,sha(p.read_bytes()),"exact" if sha(p.read_bytes())==recorded else "MISMATCH"))
        origin = git("log","--diff-filter=A","--format=%H","--",n).decode().splitlines()
        if origin:
            committed = git("show","HEAD:"+n)
            known = digests(n)
            head_status = "exact" if sha(committed)==known["bytes"] else "checkout-EOL" if sha(committed) in (known.get("LF"),known.get("CRLF")) else "MISMATCH"
            rows.append((n,"document/HEAD",n,sha(committed),known["bytes"],head_status))
            first = git("show",origin[-1]+":"+n)
            h = sha(first)
            raw = digests(n)
            status = "exact" if h==raw["bytes"] else "checkout-EOL" if h in raw.values() else "changed-since-first-commit"
            rows.append((n,"document/first Git "+origin[-1][:10],n,h,raw["bytes"],status))
        elif not expected.exists():
            rows.append((n,"document/reference",n,"",sha(p.read_bytes()),"no-independent-document-pin"))
        if p.suffix != ".json" or p in archived:
            continue
        for trail, h, item in leaves(json.loads(p.read_bytes())):
            k = trail[-1]
            link = k.split("#")[0] if "/" in k else ""
            if k in ("sha256","model_sha256"):
                link = next((item[i] for i in ("file","filename","model_file","path") if isinstance(item.get(i),str)),link)
            if n.endswith("efficientat-research.json"):
                link = ".runtime/efficientat/source-a425fdc.zip" if k=="source_sha256" else ".runtime/efficientat/weights/"+link
            elif n.endswith("yamnet-manifest.json") and link:
                link = "vendor/yamnet/"+link
            elif n.endswith("litert-runtime-manifest.json") and link:
                link = ".runtime/litert-wheelhouse/"+link
            elif n=="vendor/manifest.json":
                link = mapping.get(k,"vendor/SemanticHearing/"+link)
            elif k=="source_h5_sha256":
                link = mapping[k]
            elif k=="cross_runtime_validation_sha256":
                link = "research/data/original-graph-cross-runtime7-v053/summary.json"
            elif n.endswith("/us8k-phase-e129.json") and link.endswith(".wav"):
                hits = list(Path(".runtime").glob("us8k-e128*/audio/"+link))
                if hits:
                    link = hits[0].as_posix()
            elif k=="music_sha256":
                link = item.get("music_prepared_file",item.get("music_file",""))
            if not link or ":" in link or ".." in Path(link).parts or Path(link).is_absolute():
                binding=identities.get(h)
                reason="derived-component-no-file" if k=="component_sha256" else "derived-array-no-file" if "input_hashes" in trail else "no-unambiguous-local-path"
                rows.append((n,"/".join(trail),binding[0] if binding else "",h,"","matches-inventoried-document-"+binding[1] if binding else reason))
                continue
            if sealed(link) or ("us8k" in link.lower() and Path(link).suffix.lower() in {".wav",".npy",".npz"}):
                rows.append((n,"/".join(trail),link,h,"","protected-reference-not-read"))
                continue
            opts = [link] + snapshots[Path(link).name]
            if link=="build/SemanticSirenLab.jar":
                opts.extend(x.as_posix() for folder in ("startup-d112-baseline","idle-worker-d132","japan-r98-classes") for x in (Path(".runtime")/folder).rglob("*.jar"))
            available = [x for x in dict.fromkeys(opts) if Path(x).is_file() and not sealed(x)]
            observed = digests(link)["bytes"] if link in available else ""
            status = "MISMATCH" if observed else "unavailable"
            for x in available:
                mode = next((m for m,v in digests(x).items() if v==h),None)
                if mode:
                    if x!=link:
                        status = "historical-snapshot-"+mode
                        link = link+" -> "+x
                    else:
                        status = "exact" if mode=="bytes" else mode
                    break
            if status=="MISMATCH" and link.startswith(("java/","scripts/","tests/")):
                rev=git_versions(link).get(h)
                if rev:
                    status="historical-Git-content"
                    link+=" @"+rev
            rows.append((n,"/".join(trail),link,h,observed,status))
    out = Path("research/verification/freeze-audit-dec10")
    out.mkdir(exist_ok=True,parents=True)
    with (out/"inventory.csv").open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f); w.writerow(("document","field","reference","expected_sha256","current_raw_sha256","status")); w.writerows(rows)
    print(len(protocols),len(manifests),dict(Counter(r[-1] for r in rows)))

if __name__=="__main__":
    main()
