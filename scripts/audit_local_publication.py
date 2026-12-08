"""Read-only publication review of refs, index, worktree and ignored asset names."""
import csv
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

from release_check import ROOT, DENIED, inspect, publication_issues

OUT = ROOT/".runtime/publication-audit-20261204"
POLICY = "config/publication-policy.json"
AUDIO = {".wav",".wave",".mp3",".flac",".m4a",".aac",".ogg",".opus",".aif",".aiff",".wma"}
WEIGHTS = {".pt",".pth",".onnx",".h5",".hdf5",".tflite",".ckpt",".pb",".keras",".safetensors",".weights",".torchscript",".npz",".npy",".pkl",".pickle"}
ARCHIVE = {".zip",".7z",".tar",".gz",".rar",".jar",".exe",".msi"}
HOME_PATH = re.compile(rb"(?i)(?:[a-z]:[\\/]+(?:users|documents and settings)[\\/]+|/(?:home|users)/)[^\x00-\x20<>:\"|*?\\/]{1,100}")
SIGNED = re.compile(rb"(?i)(?:[?&](?:X-Amz-Signature|Signature|X-Goog-Signature)=)[A-Za-z0-9%_-]{16,}")
INLINE_AUDIO = re.compile(rb"(?i)data:audio/[^,]{1,80};base64,[A-Za-z0-9+/]{24}")
OUT.mkdir(parents=True,exist_ok=True)


def git(*args):
    return subprocess.check_output(["git",*args],cwd=ROOT)


def names(*args):
    return [x.decode("utf8") for x in git(*args).split(b"\0") if x]


def kinds(name):
    suffix=Path(name).suffix.lower()
    hits=[]
    if suffix in AUDIO: hits.append("audio filename")
    if suffix in WEIGHTS or re.search(r"\.data-\d+-of-\d+$",name): hits.append("weights/features filename")
    if suffix in ARCHIVE: hits.append("container/binary requires review")
    if suffix in {".pem",".key",".dpapi",".p12",".pfx"} or Path(name).name.lower() in {".env","credentials.json"}: hits.append("credential filename")
    return hits


def inspect_bytes(name, data):
    result=[(i["issue"],"") for i in inspect(name,data)]
    result.extend((k,"") for k in kinds(name))
    for regex,category in ((HOME_PATH,"possible private home path"),(SIGNED,"possible signed URL"),(INLINE_AUDIO,"inline audio data")):
        lines=sorted({1+data.count(b"\n",0,m.start()) for m in regex.finditer(data)})
        if lines: result.append((category,",".join(map(str,lines))))
    if (data[:4] in (b"RIFF",b"RF64") and data[8:12]==b"WAVE") or data[:4]==b"fLaC" or data[:3]==b"ID3":
        result.append(("audio file signature",""))
    if data[:8]==b"\x89HDF\r\n\x1a\n" or data[4:8]==b"TFL3":
        result.append(("possible weights signature",""))
    return result


def main():
    findings=[]
    counts={}
    objects={}
    for line in git("rev-list","--all","--objects").decode().splitlines():
        oid,_,name=line.partition(" ")
        objects[oid]=name
    refs=git("for-each-ref","--format=%(refname)").decode().splitlines()
    trees={}
    for ref in ["HEAD",*refs]:
        tree={}
        for entry in names("ls-tree","-r","-z",ref):
            hdr,name=entry.split("\t",1)
            _,typ,oid=hdr.split()
            if typ=="blob": tree[name]=oid
        trees[ref]=tree
    trees["index"]={}
    for entry in names("ls-files","--stage","-z"):
        hdr,name=entry.split("\t",1)
        mode,oid,stage=hdr.split()
        if stage!="0":raise ValueError("Unmerged index")
        trees["index"][name]=oid
        objects.setdefault(oid,name)
    tips={}
    for scope,tree in trees.items():
        counts[scope]=len(tree)
        for name,oid in tree.items():
            tips.setdefault(oid,{}).setdefault(name,[]).append(scope)
    proc=subprocess.Popen(["git","cat-file","--batch"],cwd=ROOT,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    nblob=0
    for oid,historic_name in objects.items():
        proc.stdin.write((oid+"\n").encode())
        proc.stdin.flush()
        header=proc.stdout.readline().split()
        size=int(header[2])
        data=proc.stdout.read(size)
        if len(data)!=size or proc.stdout.read(1)!=b"\n":raise ValueError("Git stream error")
        if header[1]!=b"blob":continue
        nblob+=1
        paths=dict(tips.get(oid,{}))
        if historic_name and historic_name not in paths:paths[historic_name]=["reachable-history"]
        for name,scopes in paths.items():
            for category,lines in inspect_bytes(name,data):
                findings.append(("|".join(scopes),name,oid,category,lines))
    proc.stdin.close()
    if proc.wait()!=0:raise ValueError("Git read failed")
    work=names("ls-files","--cached","--others","--exclude-standard","-z")
    work=[name for name in work if (ROOT/name).is_file()]
    counts["working-candidates"]=len(work)
    for name in work:
        for category,lines in inspect_bytes(name,(ROOT/name).read_bytes()):
            findings.append(("working-candidates",name,"",category,lines))
    for scope,tree in trees.items():
        policy=json.loads(git("cat-file","blob",tree[POLICY])) if POLICY in tree else None
        for item in publication_issues(policy,tree):
            findings.append((scope,item["file"],"",item["issue"],""))
    for item in publication_issues(json.loads((ROOT/POLICY).read_bytes()),work):
        findings.append(("working-candidates",item["file"],"",item["issue"],""))
    ignored=names("ls-files","--others","--ignored","--exclude-standard","-z")
    ignored_rows=[(name,kind) for name in ignored if not name.startswith(".runtime/publication-audit-20261204/") for kind in kinds(name)]
    def output(name,header,rows):
        with (OUT/name).open("w",encoding="utf-8-sig",newline="") as f:
            writer=csv.writer(f);writer.writerow(header);writer.writerows(rows)
    output("candidate-findings.csv",["scope","file","blob","finding","lines"],findings)
    output("ignored-inventory.csv",["ignored_filename","category"],ignored_rows)
    result=dict(commit=git("rev-parse","HEAD").decode().strip(),policy_sha256=hashlib.sha256((ROOT/POLICY).read_bytes()).hexdigest(),
                counts=counts,reachable_blobs=nblob,ignored_files_seen=len(ignored),ignored_categories=dict(Counter(k for n,k in ignored_rows)),
                finding_counts={scope:dict(Counter(kind for scopes,n,o,kind,l in findings if scope in scopes.split("|"))) for scope in [*trees,"working-candidates","reachable-history"]},
                local_only=True)
    (OUT/"summary.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    print(json.dumps(result))


if __name__=="__main__":
    main()
