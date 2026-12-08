"""Offline publication inventory. Sealed material and ignored assets are checked by name only."""
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
from audit_local_publication import ROOT, POLICY, kinds, names, git, inspect_bytes, publication_issues

def protected(name):
    key=name.lower()
    return any(term in key for term in ("heldout","held-out","e132","post-hoc","posthoc","test-release","test-set"))

def main():
    out=ROOT/".runtime/publication-dec10"
    out.mkdir(exist_ok=True)
    prior=json.loads((ROOT/".runtime/publication-audit-20261204/summary.json").read_bytes())
    assert git("rev-parse","HEAD").decode().strip()==prior["commit"]
    assert hashlib.sha256((ROOT/POLICY).read_bytes()).hexdigest()==prior["policy_sha256"]
    work=sorted(set(names("ls-files","--cached","--others","--exclude-standard","-z")))
    hits=[]
    skipped=[]
    scanned=0
    for name in work:
        file=ROOT/name
        if not file.is_file():continue
        categories=kinds(name)
        if protected(name) or categories:
            skipped.append(name)
            hits.extend((name,k,"") for k in categories)
        else:
            scanned+=1
            hits.extend((name,k,lines) for k,lines in inspect_bytes(name,file.read_bytes()))
    hits.extend((i["file"],i["issue"],"") for i in publication_issues(json.loads((ROOT/POLICY).read_bytes()),work))
    ignored=names("ls-files","--others","--ignored","--exclude-standard","-z")
    risks=[(n,k) for n in ignored for k in kinds(n)]
    def emit(name,header,records):
        with (out/name).open("w",encoding="utf-8-sig",newline="") as f:
            w=csv.writer(f);w.writerow(header);w.writerows(records)
    emit("worktree-findings.csv",["file","finding","lines"],hits)
    emit("ignored-risk-names.csv",["file","category"],risks)
    emit("filename-only.csv",["file"],[(n,) for n in skipped])
    result=dict(head=prior["commit"],refs=git("for-each-ref","--format=%(refname) %(objectname)").decode().splitlines(),
                staged_paths=names("diff","--cached","--name-only","-z"),working_names=len(work),byte_scanned=scanned,
                filename_only=len(skipped),findings=len(hits),ignored_risks=dict(Counter(k for n,k in risks)),
                visual_review=sum(Path(n).suffix.lower() in (".jpg",".jpeg",".png") for n in work),
                earlier_reachable_blob_review=prior["reachable_blobs"],prior_report="docs/PUBLICATION_AUDIT_20261204_ZH.md")
    (out/"summary.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    print(json.dumps(result))
if __name__=="__main__":
    main()
