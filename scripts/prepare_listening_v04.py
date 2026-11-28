"""Local-only randomized listening materials; never plays audio or invents human labels."""
import argparse,csv,hashlib,json,random,shutil,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main(out):
    if out.exists():raise FileExistsError('Preserve existing listening materials')
    source=ROOT/'experiments/quality-audit-v04'
    refs=json.loads((source/'sources.json').read_text(encoding='utf-8'))
    with (source/'metrics.csv').open(encoding='utf-8-sig') as f:rows=list(csv.DictReader(f))
    selected=[]
    # Predeclared numerical extreme selection, not claims of perceptual success/failure.
    for target in ('siren','car_horn'):
        for snr in ('0','20'):
            values=[r for r in rows if r['target']==target and r['mode']=='original' and r['snr_db']==snr and r['clean_reference']=='False' and r['si_sdri_db']]
            values.sort(key=lambda r:float(r['si_sdri_db']))
            selected.extend([dict(values[0],selection='lowest component SI-SDRi'),dict(values[-1],selection='highest component SI-SDRi')])
    for ident in ('japan_kyoto','japan_kyoto2','horn_short_534926'):
        row=next(r for r in rows if r['source']==ident and r['mode']=='original' and r['snr_db']=='0')
        if not any(r['source']==ident and r['snr_db']=='0' for r in selected):selected.append(dict(row,selection='predeclared Japan/new-horn focus'))
    rng=random.Random(20261128);rng.shuffle(selected);out.mkdir(parents=True);key=[];templates=[];manifest=[]
    (out/'research-policy.json').write_text(json.dumps(dict(public_export_allowed=False,reason='Future listener labels and free-text notes are private by default; only aggregate counts may be deliberately published'),indent=2),encoding='utf-8')
    for index,row in enumerate(selected,1):
        ident=f'T{index:03d}';folder=out/ident;folder.mkdir();case=source/row['source']/f"snr{int(row['snr_db']):+03d}"
        mapping=['mixture','output'];rng.shuffle(mapping)
        for role,filename in [('reference','reference'),('A',mapping[0]),('B',mapping[1])]:
            destination=folder/(role+'.wav');shutil.copyfile(case/(filename+'.wav'),destination)
            manifest.append(dict(file=destination.relative_to(out).as_posix(),sha256=hashlib.sha256(destination.read_bytes()).hexdigest(),original=(case/(filename+'.wav')).relative_to(ROOT).as_posix()))
        key.append(dict(trial_id=ident,source=row['source'],target=row['target'],snr_db=int(row['snr_db']),selection=row['selection'],A=mapping[0],B=mapping[1],component_si_sdri_db=float(row['si_sdri_db'])))
        templates.append(dict(trial_id=ident,target_requested=row['target'],reference_target_present='',reference_target_verified='',A_target_audible='',B_target_audible='',A_retention_rating_1_to_5='',B_retention_rating_1_to_5='',uncertain='',notes=''))
    with (out/'LISTENER_LABELS.csv').open('w',newline='',encoding='utf-8-sig') as f:w=csv.DictWriter(f,list(templates[0]));w.writeheader();w.writerows(templates)
    (out/'REVEAL_KEY.json').write_text(json.dumps(key,indent=2,ensure_ascii=False),encoding='utf-8')
    (out/'SOURCE_CREDITS.json').write_text(json.dumps([r for r in refs if r['id'] in {x['source'] for x in key}],indent=2,ensure_ascii=False),encoding='utf-8')
    (out/'SHA256.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    (out/'README.md').write_text('''# 本机试听材料：尚未进行人工试听

只供本人室内、低音量、有线耳机受控研究，程序不会播放。A/B顺序随机；查看REVEAL_KEY会揭盲。SOURCE_CREDITS含来源/许可，可在评分后查阅；本设计不是已执行的双盲实验。

每个目录有原录音组件reference及随机排列的mixture/output。波形字节直接复制，未单独归一化输出或补偿增益，先自行降低系统音量，同一对保持音量不变。参考含原背景，不是认证纯净目标。听不确定就填uncertain，不强行填写0/1。

先判断reference是否确有目标，再分别判断A/B是否有同一种可辨目标。只有本人完成听审后，才可将揭盲映射后的标签整理为evaluate_annotations所需二元CSV。空白不是0，音量非零不是检出，模型分数不是人工结论。

选择包含每目标在0/20dB按录音组件SI-SDRi排名的两端，并补入日本京都和新增短喇叭。不是随机总体样本，不能用本小包估计真实交通误报率或国家准确率；多SNR共享原源不独立。未收集个人信息，没有编造听觉评分、MOS或准确率。

音频仅本机保存，不上传GitHub，不随源码迁移ZIP分发。来源许可见SOURCE_CREDITS，跨机可使用明确源链接重建。图表中的成功/失败只能表示数值排名，真正听觉好坏待本人确认。
''',encoding='utf-8')
    summary=dict(trials=len(key),unique_sources=len({r['source'] for r in key}),human_listening_performed=False,labels_filled=0,physical_audio_opened=False,seed=20261128,selection_is_not_random_population_sample=True)
    (out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    destination=ROOT.parent/'SemanticSirenLab-listening-v04-local.zip'
    if destination.exists():raise FileExistsError('Existing local listening ZIP preserved')
    with zipfile.ZipFile(destination,'w',zipfile.ZIP_DEFLATED,compresslevel=3) as archive:
        for path in sorted(out.rglob('*')):
            if path.is_file():archive.write(path,'listening-v04/'+path.relative_to(out).as_posix())
    with zipfile.ZipFile(destination) as archive:
        if archive.testzip():raise RuntimeError('Listening ZIP CRC failed')
    print(json.dumps(summary));print('Local listening ZIP SHA256',hashlib.sha256(destination.read_bytes()).hexdigest())
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();main(a.output.resolve())
