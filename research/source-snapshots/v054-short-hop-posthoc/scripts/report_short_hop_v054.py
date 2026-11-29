"""Publish only the frozen licensed-file experiment; never sweep user detections."""
import csv,hashlib,json,shutil,sys
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'experiments/short-hop-v054'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,data):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def main():
    import numpy as np
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import soundfile as sf
    protocol=read(OUT/'protocol.json');summary=read(OUT/'summary.json');sources=read(OUT/'sources.json');cases=read(OUT/'cases.json');resources={r['case_id']:r for r in read(OUT/'case-resources.json')}
    assert summary['complete'] and summary['cases']==183 and summary['contexts']==7686
    assert read(OUT/'research-policy.json')['public_export_allowed'] and not summary['physical_audio_opened']
    for name,digest in protocol['hashes'].items():assert sha(ROOT/name)==digest,name
    rows=list(csv.DictReader((OUT/'replay.csv').open(encoding='utf-8')));assert len(rows)==1098
    destination=ROOT/'research/data/short-hop-v054';destination.mkdir(parents=True,exist_ok=True)
    for name in ('protocol.json','sources.json','cases.json','case-resources.json','summary.json','windows.csv','replay.csv','replay.csv.json'):
        target=destination/name
        if target.exists():assert target.read_bytes()==(OUT/name).read_bytes(),'Immutable export differs'
        else:shutil.copyfile(OUT/name,target)
    snapshot=ROOT/'research/source-snapshots/v054-short-hop'
    for name in ('scripts/short_hop_study_v054.py','tests/java/ShortHopReplayStudy.java','java/src/lab/WarningState.java','backend/litert_yamnet.py','backend/preprocessing.py'):
        target=snapshot/name;target.parent.mkdir(parents=True,exist_ok=True)
        if target.exists():assert target.read_bytes()==(ROOT/name).read_bytes()
        else:shutil.copyfile(ROOT/name,target)
    results=[]
    for hop in (120,240,480):
        for confirm in (1,2):
            chosen=[r for r in rows if int(r['hop_ms'])==hop and int(r['confirm_windows'])==confirm and not r['case_id'].startswith('bg')]
            bg=[r for r in rows if int(r['hop_ms'])==hop and int(r['confirm_windows'])==confirm and r['case_id'].startswith('bg')]
            delays=[int(r['first_minus_scheduled_insertion_ms']) for r in chosen if r['first_minus_scheduled_insertion_ms']!='' and int(r['first_minus_scheduled_insertion_ms'])>=0]
            results.append(dict(hop_ms=hop,confirm_windows=confirm,constructed_target_recording_cases=180,
                activated_cases=sum(int(r['activation_count'])>0 for r in chosen),no_activation_cases=sum(int(r['activation_count'])==0 for r in chosen),
                before_insertion_cases=sum(r['before_scheduled_insertion']=='true' for r in chosen),
                activated_background_recording_cases=sum(int(r['activation_count'])>0 for r in bg),background_cases=3,
                context_delay_p50_ms=float(np.median(delays)) if delays else None,context_delay_p95_ms=float(np.percentile(delays,95)) if delays else None,
                nominal_model_budget_mean=float(np.mean([float(r['nominal_model_budget_fraction_6s']) for r in chosen]))))
    with (destination/'configuration-summary.csv').open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(results[0]));writer.writeheader();writer.writerows(results)
    by_source=[]
    for index,source in enumerate(sources['targets']):
        values=[r for r in rows if r['case_id'].startswith(f'h{index}-')]
        for hop,confirm in ((120,1),(120,2),(240,2),(480,2)):
            subset=[r for r in values if int(r['hop_ms'])==hop and int(r['confirm_windows'])==confirm]
            by_source.append(dict(target_index=index,source_group=source['source_group'],source_sha256=source['sha256'],hop_ms=hop,confirm=confirm,cases=len(subset),activated_cases=sum(int(r['activation_count'])>0 for r in subset)))
    write(destination/'by-source.json',by_source)
    labels=list(csv.DictReader((ROOT/'vendor/yamnet/yamnet_class_map.csv').open(encoding='utf-8')))
    candidates=[]
    for i in range(5):
        case_id=f'h{i}-b0-d960-s15'
        with np.load(OUT/'checkpoints'/(case_id+'.npz'),allow_pickle=False) as cache:
            relevant=(cache['frames']>=132300)&(cache['frames']<=132300+42336+42998);scores=cache['scores'][relevant];selected=scores[int(np.argmax(scores[:,302]))];top=np.argsort(selected)[-5:][::-1]
            candidates.append(dict(case_id=case_id,source_group=sources['targets'][i]['source_group'],maximum_horn_in_scheduled_region=float(selected[302]),siren_at_same_context=float(selected[390]),top5_at_horn_max=[dict(index=int(k),name=labels[k]['display_name'],score=float(selected[k])) for k in top],scope='Metadata horn recording excerpt; no reviewed event or error label'))
    write(destination/'representative-score-candidates.json',candidates)
    # Same condition for all five source groups, plus short counterpart and backgrounds.
    # Selection is transparent; these are listening candidates, never judged successes/failures.
    sys.path.insert(0,str(ROOT/'scripts'));from short_hop_study_v054 import waveform
    audio=ROOT/'samples/detection-hop-v054';audio.mkdir(parents=True,exist_ok=True);inventory=[]
    selected_ids=[f'h{i}-b0-d960-s15' for i in range(5)]+['h0-b0-d120-s15','bg0','bg1','bg2']
    for case_id in selected_ids:
        case=next(c for c in cases if c['case_id']==case_id);mono,detail=waveform(case,sources,np,sf);assert detail['wav_sha256']==resources[case_id]['wav_sha256']
        path=audio/(case_id+'.wav')
        if not path.exists():sf.write(path,np.column_stack((mono,mono)),44100,subtype='PCM_16')
        assert sha(path)==detail['wav_sha256']
        inventory.append(dict(case_id=case_id,file=path.relative_to(ROOT).as_posix(),sha256=sha(path),kind='Artificial recording mixture; mono duplicated to stereo, not binaural or AI extraction',source_recordings=[sources['backgrounds'][case['background_index']]]+([] if case['target_index'] is None else [sources['targets'][case['target_index']]]),human_listened=False,audio_played=False))
    write(audio/'manifest.json',inventory);write(destination/'listening-inventory.json',inventory)
    figures=ROOT/'research/figures';figures.mkdir(parents=True,exist_ok=True);fig,axes=plt.subplots(1,2,figsize=(11,4.2))
    for confirm,color in ((1,'#0085c9'),(2,'#d68120')):
        selected=[r for r in results if r['confirm_windows']==confirm]
        axes[0].plot([r['hop_ms'] for r in selected],[r['activated_cases'] for r in selected],'o-',label=f'Confirm {confirm}',color=color)
    axes[0].set(xlabel='Context hop (ms)',ylabel='Constructed cases with activation (count)',title='180 constructions from 5 horn source groups');axes[0].set_xticks([120,240,480]);axes[0].legend();axes[0].grid(alpha=.2)
    selected=[r for r in results if r['confirm_windows']==1];axes[1].bar([str(r['hop_ms']) for r in selected],[r['nominal_model_budget_mean'] for r in selected],color='#0085c9');axes[1].set(xlabel='Context hop (ms)',ylabel='Measured subset model time / 6s',title='Nominal offline budget; excludes App / IO')
    fig.suptitle('Cached score replay; no event labels, accuracy or acoustic delay');fig.tight_layout();fig.savefig(figures/'short-hop-v054.png',dpi=180);plt.close(fig)
    # Register a separate post-hoc question before computing matched-span outcomes.
    plan=OUT/'matched-span-posthoc-plan.json'
    if not plan.exists():write(plan,dict(created_utc=datetime.now(timezone.utc).isoformat(),kind='Post-hoc extension, not part of original confirm1/2 protocol',observed_motivation='Confirm2 at120ms requires only120ms between high observations vs480ms at480ms; raw activation counts confound observation spacing and evidence span',fixed_before_matched_results=True,settings=[dict(hop_ms=120,confirm_windows=5),dict(hop_ms=240,confirm_windows=3),dict(hop_ms=480,confirm_windows=2)],minimum_first_to_last_observation_span_ms=480,thresholds_unchanged=.35,no_new_inference=True,limitation='Equal first-to-last span still has different numbers of intermediate score checks; not identical semantic evidence or independent observations'))
    shutil.copyfile(plan,destination/plan.name)
    text='''# 短汽车喇叭片段：更新间隔与连续确认实验

183个人工构造输入来自8个真实来源ID组（5汽车喇叭，engine/wind/rain各1），其中180个目标录音插入条件和3个仅背景录音条件。它们不是183个独立真实录音或已标注事件。所有分数实际来自同一未改权重的原始图Float LiteRT，未开mic/声音。

先固定按来源SHA选择5个未在旧项目使用的喇叭组和3个背景组，不参考本次AI分数；取最高240ms RMS附近的120/240/480/960ms人工裁剪，5ms边缘淡化，再于6s背景的第3s插入。RMS组件比例-5/5/15dB只描述录音组件，目标录音本身可能有背景，不能称干净语义SNR。人工裁剪时长不等于人审喇叭事件时长。所有处理/源哈希/许可证/裁剪位置/增益公开记录。

一次推理120ms网格42个完整975ms上下文，240/480ms取相同网格的2/4倍子集，避免重复模型调用；尾窗不补零。累计7686窗，完整521分数checkpoint仅本地，公开两警告类CSV及输入向量SHA。先4条件预检、后179条件恢复，共两次模型会话，不是同一次冷启动性能实验。每次会话仅一个CPU1模型，无TensorFlow。真实Java17的生产WarningState对缓存分数进行1098行重放，保持阈值0.35、结束保持/冷却/恢复不变，App正常480ms默认没有改动。

## 观测计数（不能称检出率）

|更新ms|确认窗|180构造中激活数|未激活数|插入后激活的上下文延迟P50/P95ms|模型时间/6s名义预算|
|---|---|---|---|---|---|
'''
    for r in results:text+=f"|{r['hop_ms']}|{r['confirm_windows']}|{r['activated_cases']}|{r['no_activation_cases']}|{r['context_delay_p50_ms']}/{r['context_delay_p95_ms']}|{r['nominal_model_budget_mean']:.6f}|\n"
    text+='''
三个仅背景录音条件没有激活，但未经人审不能据此报告0%误报率。本次没有插入之前的激活；若发生会原样保留负延迟，不删掉。报告的延迟是首次警告所在的输入上下文末端减人工安排插入时刻，包含采样网格/确认，未加入实时输入、模型实际到达、GUI、Windows声卡或声学传播；不是真实响应时间。

更密集网格的窗口高度重叠，不能算独立观察。固定“2窗”时，120ms配置的最小观察跨度仅120ms，而480ms是480ms，因此激活数增加同时改变了确认时间条件，不能简单归因于更新更快。已在看匹配跨度结果之前另存明确的事后扩展计划：120ms×5窗、240ms×3窗、480ms×2窗都使首末观察跨度至少480ms，仍有中间检查数不同的限制；不重新推理、不调阈值来追求漂亮结果。

模型预算由同一缓存中实测调用时间对子集求和/6s，且不包含导入、预处理/IPC/GUI或后台争用，不是实时App RTF/CPU。case-resources.json另有离线批处理CPU时间/墙钟和RSS，不能拿它与实时低占用直接比较。背景机负载未隔离。本研究没有提供分类准确率、漏报率、误报率、SI-SDR或人耳评价。

![实际缓存重放与名义预算](../research/figures/short-hop-v054.png)

按每个喇叭组固定相同engine背景/960ms/+15dB条件保存5个试听候选、一个120ms对照和3背景，共9个人工混合WAV，仅本地samples/detection-hop-v054；来源、许可和SHA见listening-inventory.json。它们不是人工确认的成功/失败，未播放，也没有伪造AI提取音频。representative-score-candidates.json记录各组该条件的实际Horn最大窗及官方top5分数，供之后解释/试听，不能只凭元数据断言模型判错。

结论限于这5个目标来源与3个背景：值得继续研究更密集更新和等时间跨度确认，但暂不切换默认配置，仍缺人审事件边界/可靠负样本、真实输入流负载、ThinkPad与耳机验证。所有旧研究和39.pt提取成果保留。
'''
    (ROOT/'docs/SHORT_HOP_V054.md').write_text(text,encoding='utf-8')
    print(json.dumps(dict(published_contexts=7686,replay_rows=1098,activation_counts=[r['activated_cases'] for r in results],listening_candidates=len(inventory),model_inference_repeated=False,physical_audio=False)))
if __name__=='__main__':main()
