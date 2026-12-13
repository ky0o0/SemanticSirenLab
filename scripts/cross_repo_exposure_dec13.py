import json,re,sys,csv,collections
def ids_from(path):
    s=open(path,encoding='utf-8').read()
    out=set(re.findall(r'freesound:(\d+)',s))|set(re.findall(r'"originalRecordingID":\s*"(\d+)"',s))
    out|=set(re.findall(r'(?<!\d)(\d{2,6})-\d+-\d+-\d+\.wav',s))|set(re.findall(r'freesound\.org/s/(\d+)/',s))
    return out
src={'traffic-sound-guardian-v1@e1b54b0:research/yamnet/large/RESULTS.json':'/tmp/v1large.json',
     'traffic-sound-guardian-v1@e1b54b0:research/yamnet/scale/RESULTS.json':'/tmp/v1scale.json',
     'traffic-sound-guardian-v1@1145968:research/bicycle-bell/results/20261102-v1/manifest.json':'/tmp/v1bell.json'}
v1={k:ids_from(p) for k,p in src.items()}
rows=json.load(open('/tmp/e130r2.json'))['selection_rows']
out=[]
for r in rows:
    hits=[k for k,v in v1.items() if r['fsID'] in v]
    out.append({'study':'E130/E131/E132','role':r['role'],'class':r['class'],'slice_file_name':r['slice_file_name'],'freesound_id':r['fsID'],'fold':r['fold'],
                'prior_v1_exposure':'yes' if hits else 'not found in checked records','v1_records':' | '.join(hits)})
w=csv.DictWriter(open(sys.argv[1],'w',newline='',encoding='utf-8'),fieldnames=list(out[0].keys()));w.writeheader();w.writerows(out)
c=collections.Counter((o['role'],o['prior_v1_exposure']) for o in out)
summ={'checked_v1_records':{k:len(v) for k,v in v1.items()},'e130_rows':len(out),'by_role':{role:{'total':sum(v for (r2,_),v in c.items() if r2==role),'exposed':c[(role,'yes')]} for role in ('train','validation','test')},
      'test_exposed':[{k:o[k] for k in ('class','slice_file_name','v1_records')} for o in out if o['role']=='test' and o['prior_v1_exposure']=='yes'],
      'target_test_exposed':sum(1 for o in out if o['role']=='test' and o['prior_v1_exposure']=='yes' and o['class'] in ('car_horn','siren')),
      'target_test_total':sum(1 for o in out if o['role']=='test' and o['class'] in ('car_horn','siren'))}
json.dump(summ,open(sys.argv[2],'w',encoding='utf-8'),ensure_ascii=False,indent=2)
print(json.dumps(summ,ensure_ascii=False,indent=1))
