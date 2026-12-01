"""Reject declared split leakage through known source/derivative relationships.

Known author/pack groups are conservative policy links, not proof of a shared
physical recording. Passing cannot establish unknown alias/pretraining isolation.
"""
import argparse
import hashlib
import json
from pathlib import Path

RELATIONS={'derived_from','same_recording','conservative_author_group','conservative_pack_group'}
ROLES={'train','validation','test','exploratory','reserved'}


def audit(assignments,edges):
    parents={}
    def valid_id(value):
        return isinstance(value,str) and bool(value) and value==value.strip() and not any(ord(c)<32 for c in value)
    def find(node):
        parents.setdefault(node,node)
        while parents[node]!=node:
            parents[node]=parents[parents[node]];node=parents[node]
        return node
    def union(a,b):
        a,b=find(a),find(b)
        if a!=b:parents[max(a,b)]=min(a,b)
    seen_edges=set()
    for edge in edges:
        if edge.get('relation') not in RELATIONS or not edge.get('evidence'):
            raise ValueError('Known relation type and explicit evidence are required')
        a,b=edge.get('child'),edge.get('parent')
        if not valid_id(a) or not valid_id(b) or a==b:
            raise ValueError('Expected distinct nonempty lineage node strings')
        key=(a,b,edge['relation'])
        if key in seen_edges:raise ValueError('Duplicate lineage declaration')
        seen_edges.add(key);union(a,b)
    records={};seen=set()
    for row in assignments:
        study,item,role=row.get('study'),row.get('item'),row.get('role')
        if not valid_id(study) or not valid_id(item) or role not in ROLES:
            raise ValueError('Expected study/item and supported declared role')
        if (study,item) in seen:raise ValueError('Duplicate study/item assignment')
        seen.add((study,item));records.setdefault((study,find(item)),[]).append(row)
    conflicts=[]
    for (study,_root),rows in records.items():
        roles=sorted({row['role'] for row in rows})
        if len(roles)>1:
            conflicts.append(dict(study=study,roles=roles,items=sorted(row['item'] for row in rows)))
    components={}
    for node in list(parents):components.setdefault(find(node),[]).append(node)
    identities={key:hashlib.sha256(json.dumps(sorted(nodes),ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
                for key,nodes in components.items()}
    return dict(passed=not conflicts,assignments=len(assignments),declared_relations=len(edges),
                known_components=len(components),conflicts=conflicts,
                assignment_components=[dict(study=r['study'],item=r['item'],role=r['role'],
                    component_sha256=identities[find(r['item'])]) for r in assignments],
                unknown_aliases_or_pretraining_independence_proven=False,
                actual_training_or_model_execution_performed=False,
                scope='Declared roles and known/conservative provenance only; separate event-label and project-exposure gates remain required')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--assignments',type=Path,required=True);p.add_argument('--edges',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():raise FileExistsError('Preserve prior decision')
    assignments=json.loads(a.assignments.read_text(encoding='utf-8'));edges=json.loads(a.edges.read_text(encoding='utf-8'))
    result=audit(assignments,edges);a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(result))
    raise SystemExit(0 if result['passed'] else 2)
