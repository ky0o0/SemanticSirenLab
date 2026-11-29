"""Recover and report completed immutable score checkpoints; no AI/model/device import."""
import csv,hashlib,json,shutil
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];RUN=ROOT/'experiments/japan-input-v055'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,data):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def main():
    import numpy as np
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    protocol=read(RUN/'protocol.json');conditions=read(RUN/'conditions.json');sources=read(RUN/'sources.json');digest=sha(RUN/'protocol.json')
    snapshot=ROOT/'research/source-snapshots/v055-japan-measured'
    for name,value in protocol['hashes'].items():
        location=ROOT/name
        if sha(location)!=value:
            location=snapshot/name
            if not location.is_file() or sha(location)!=value:raise RuntimeError('Measured dependency hash mismatch: '+name)
    for source in sources:
        if sha(ROOT/source['file'])!=source['sha256']:raise RuntimeError('Source recording changed')
    fields=['source_id','mode','input_end_frame','real_input_end_frame','artificial_padding_frames','input_vector_sha256','siren390','horn302','toot303','police317','ambulance318','fire319','civil391','model_ms','model_timing_reused_from_same_vector','rss_bytes']
    reference={(r['source_id'],int(r['input_end_frame'])):r for r in csv.DictReader((ROOT/'experiments/original-graph-control-v053/windows.csv').open(encoding='utf-8'))}
    rows=[];unique={};errors=[];per_case=[];parity_count=0;parity=[]
    for case in conditions:
        prepared_path=RUN/'vectors'/(case['case_id']+'.npz')
        if sha(prepared_path)!=case['vector_archive_sha256']:raise RuntimeError('Prepared audio vectors changed')
        with np.load(prepared_path,allow_pickle=False) as prepared,np.load(RUN/'checkpoints'/(case['case_id']+'.npz'),allow_pickle=False) as saved:
            if str(saved['protocol_sha256'])!=digest or saved['scores'].shape!=(case['windows'],521):raise RuntimeError('Incomplete score checkpoint')
            if case['mode']=='app_stereo_mean':
                java_rows=list(csv.DictReader((RUN/(case['source_id']+'-java-mono.csv')).open(encoding='utf-8')))
                if len(java_rows)!=len(prepared['frames']):raise RuntimeError('Actual Java context count differs')
                if not all(int(r['input_end_frame'])==int(prepared['frames'][i]) and r['mono44100_sha256']==str(prepared['window_mono44100_sha256'][i]) for i,r in enumerate(java_rows)):raise RuntimeError('Actual production Java window differs')
                parity_count+=len(java_rows);parity.append(dict(source_id=case['source_id'],contexts=len(java_rows),java_context_csv_sha256=sha(RUN/(case['source_id']+'-java-mono.csv'))))
            for i,end in enumerate(prepared['frames']):
                score=saved['scores'][i];key=str(saved['input_vector_sha256'][i]);ms=float(saved['model_ms'][i]);rss=int(saved['rss_bytes'][i])
                if not np.isfinite(score).all() or np.any((score<0)|(score>1)):raise RuntimeError('Invalid actual sigmoid result')
                if key in unique:
                    if not np.array_equal(unique[key][0],score):raise RuntimeError('Identical tensor has inconsistent cached score')
                else:unique[key]=(score.copy(),ms,rss)
                row=dict(zip(fields,[case['source_id'],case['mode'],int(end),min(int(end),case['frames']),int(prepared['padding'][i]),key,*[float(score[k]) for k in (390,302,303,317,318,319,391)],ms,bool(saved['score_cache_reused'][i]),rss]));rows.append(row)
                if case['mode']=='legacy_reference':
                    old=reference[case['source_id'],int(end)]
                    if old['input_pcm_sha256']!=key:raise RuntimeError('Legacy input SHA no longer agrees')
                    errors.extend([abs(float(score[390])-float(old['original_graph_lite_siren'])),abs(float(score[302])-float(old['original_graph_lite_horn']))])
            valid=np.array(prepared['padding'])==0;s=saved['scores'][valid]
            per_case.append(dict(source_id=case['source_id'],mode=case['mode'],contexts=case['windows'],nonpadded_contexts=int(valid.sum()),peak_siren390=float(s[:,390].max()),mean_siren390=float(s[:,390].mean()),peak_ambulance318=float(s[:,318].max()),peak_road_family=float(s[:,[390,317,318,319]].max()),siren390_above035=int(np.count_nonzero(s[:,390]>=.35)),ambulance318_above035=int(np.count_nonzero(s[:,318]>=.35)),road_family_above035=int(np.count_nonzero(s[:,[390,317,318,319]].max(axis=1)>=.35))))
    assert len(rows)==388 and len(errors)==194 and parity_count==97
    with (RUN/'windows.csv').open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader();writer.writerows(rows)
    times=np.array([v[1] for v in unique.values()]);summary=dict(complete=True,source_recordings=3,source_groups=3,conditions=12,context_observations=len(rows),unique_inferred_vectors=len(unique),maximum_legacy_two_target_difference=max(errors),legacy_fixed_tolerance=1e-4,legacy_two_target_tolerance_passed=max(errors)<=1e-4,
        actual_java_pcm_window_parity_contexts=97,unique_model_ms=dict(mean=float(times.mean()),p50=float(np.percentile(times,50)),p95=float(np.percentile(times,95)),p99=float(np.percentile(times,99)),max=float(times.max())),
        maximum_observed_backend_rss_bytes=max(v[2] for v in unique.values()),physical_audio_opened=False,default_app_changed=False,accuracy_measured=False,export_recovered_without_new_inference=True,notes='All12 inference checkpoints completed before CSV DictWriter/list reporting failure. Separate exporter validates protocol/input/score hashes and recovers derived CSV without changing scores or metric rules. Timing uses unique actual calls only, excludes import/GUI/acoustics')
    write(RUN/'summary.json',summary);write(RUN/'status.json',dict(complete=True,completed_conditions=12,export_recovered_without_inference=True));write(RUN/'condition-summary.json',per_case)
    dest=ROOT/'research/data/japan-input-v055';dest.mkdir(parents=True,exist_ok=True)
    for name in ('protocol.json','sources.json','conditions.json','channels.json','summary.json','condition-summary.json','windows.csv'):
        target=dest/name
        if target.exists() and target.read_bytes()!=(RUN/name).read_bytes():raise RuntimeError('Published immutable file differs: '+name)
        if not target.exists():shutil.copyfile(RUN/name,target)
    write(dest/'java-input-parity.json',dict(passed=True,java_runtime='17.0.21.1+2',contexts=97,sources=parity,code='tests/java/JapanInputWindowParity.java',scope='Actual production AudioEngine.decodeInto and WarningWindowBuffer against NumPy prepared window hashes on imported PCM file; no devices/models'))
    write(dest/'export-recovery.json',dict(recovered=True,new_model_calls=0,inference_checkpoints_complete=12,observations=388,reporter_sha256=sha(Path(__file__)),measured_script_sha256=protocol['hashes']['scripts/japan_input_study_v055.py'],failed_csv_header_only_sha256=sha(RUN/'windows-export-failed.csv'),scores_or_metric_rules_changed=False))
    pages=[dict(source_id='japan_kyoto',url='https://freesound.org/people/MrAuralization/sounds/168621/',author='MrAuralization',license='CC BY4.0',author_claim='京都经过的救护车，Zoom H1，原始44.1kHz/24bit立体声',preview_actual='Registered lossy MP3 decoded44100Hz stereo,15.51093s'),dict(source_id='japan_chiba',url='https://freesound.org/people/RutgerMuller/sounds/613280/',author='RutgerMuller',license='CC0',author_claim='日本千叶场景，作者推测松户，2016年10月Zoom H2n Stereo MS/96kHz/24bit，开头警笛截断',preview_actual='Registered lossy MP3 decoded48000Hz stereo,22.03325s; not96kHz master'),dict(source_id='japan_kyoto2',url='https://freesound.org/people/Trinity101/sounds/70052/',author='Trinity101',license='CC BY-NC3.0 noncommercial',author_claim='作者标为京都的日本救护车警笛，原始44.1kHz/16bit立体声',preview_actual='Registered lossy MP3 decoded44100Hz stereo,10.03107s')]
    write(dest/'source-page-verification.json',dict(checked_utc_date='2026-11-29',primary_author_pages=pages,human_listened=False,no_new_audio_download=True,claims_not_independent_event_labels=True))
    for name in ('scripts/litert_fullscore_worker_v053.py','backend/detect_prepare.py','backend/litert_yamnet.py','backend/preprocessing.py','tests/java/JapanInputWindowParity.java','scripts/report_japan_input_v055.py','scripts/run_bounded_research.py'):
        target=snapshot/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/name,target)
    fig,axes=plt.subplots(3,1,figsize=(10,8.2),sharey=True)
    for ax,source in zip(axes,sources):
        chosen=[r for r in rows if r['source_id']==source['id'] and r['mode']=='app_stereo_mean'];x=[r['input_end_frame']/44100 for r in chosen]
        for key,label,color in [('siren390','Siren390','#0085c9'),('ambulance318','Ambulance318','#d68120'),('police317','Police317','#428347')]:ax.plot(x,[r[key] for r in chosen],label=label,color=color)
        ax.axvline(chosen[-1]['real_input_end_frame']/44100,ls=':',color='gray',label='Real file end');ax.set(title=source['id']+' / App imported stereo mean',ylim=(0,1),ylabel='Actual sigmoid score');ax.grid(alpha=.2)
    axes[0].legend(ncol=4,fontsize=8);axes[-1].set_xlabel('Input context end (s); final context has explicit zero padding');fig.suptitle('Three author-described Japanese field previews; no reviewed event labels');fig.tight_layout();figure=ROOT/'research/figures/japan-input-v055.png';fig.savefig(figure,dpi=180);plt.close(fig)
    text='''# 日本录音：官方子类、真实App导入与声道诊断

只使用既有3条许可录音，不下载新音频、不开设备。先复查作者页面：

- [MrAuralization /168621](https://freesound.org/people/MrAuralization/sounds/168621/)描述京都经过的救护车、Zoom H1，CC BY4.0。
- [RutgerMuller /613280](https://freesound.org/people/RutgerMuller/sounds/613280/)描述千叶、推测松户的场景，Stereo MS原母带96kHz，CC0，开头警笛已截断。**现有MP3预览实际48kHz，未取得96kHz原母带。**
- [Trinity101 /70052](https://freesound.org/people/Trinity101/sounds/70052/)标为京都日本救护车警笛，CC BY-NC3.0，仅非商业研究。

这支持来源描述，不代替独立事件审核或本人听觉；3个来源不是388个独立录音，没有干净参考或训练集不重叠证明。容器双声道不是已验证双耳，压缩预览不是原始母带。

## 预先固定与真实输入对应

12条件=每条的旧原始均值参考、实际生产detect_prepare导入后的立体声均值、同一导入PCM的仅左/仅右。左右选择共享同一个导入增益，未分别放大来追求高分。YAMNet本身消费单声道；没有给它换网络或双耳模型。相同float单声道复制后再平均逐样本完全相同，作为数学对照不重复推理，也不当真实双耳。

推理前，全部97个旧参考16k输入SHA与冻结739控制里的相同源逐窗完全一致；另用实际Java AudioEngine.decodeInto/WarningWindowBuffer读取生产导入WAV，97个44.1k单声道窗口SHA与新研究输入完全一致。每条最后1窗人工补零明确标记，过阈值小计只用未补零上下文，完整CSV仍保留尾窗。

所有12条件/388上下文先完成了完整521检查点；初版脚本把list交给DictWriter，导致派生CSV导出失败。固定协议与实测源码保留，独立导出器逐一核对输入/分数/协议SHA后恢复，没有重新推理、改分数、阈值或指标规则。完整521矩阵及含音频的向量只在本地experiments，不上传。原图Float LiteRT CPU1独立子进程，未导入TensorFlow，不是重新训练。

## 未补零窗口的实际分数小计

以下是阈值覆盖描述，**不是检出率或识别准确率**。道路子类max(390/317/318/319)仅是研究派生列，正常App仍390/302。

|来源|输入方式|非补零窗|390峰值|救护车318峰值|390过0.35窗|318过0.35窗|道路家族过0.35窗|
|---|---|---|---|---|---|---|---|
'''
    for case in per_case:text+=f"|{case['source_id']}|{case['mode']}|{case['nonpadded_contexts']}|{case['peak_siren390']:.6f}|{case['peak_ambulance318']:.6f}|{case['siren390_above035']}|{case['ambulance318_above035']}|{case['road_family_above035']}|\n"
    text+=f"\n97个旧参考的390/302数值与原图控制最大差{max(errors):.12f}，固定1e-4{'通过' if max(errors)<=1e-4 else '失败（保留失败，不放宽容差）'}；未声称重新证明所有521类，因为旧控制只存了这些类别的标量及全类最大差。388个观察对应{len(unique)}个实际不同输入调用；唯一调用均值{times.mean():.6f}ms/P99 {np.percentile(times,99):.6f}ms，不是完整App或声学延迟，也不与别的音源阶段直接当优化前后比较。\n"
    text+='''
![真实导入后的日本录音分数](../research/figures/japan-input-v055.png)

## 可解释的边界

旧原始参考与App导入同时涉及全局削峰缩放、PCM16量化、声道平均/重采样顺序，分数差异不能单凭高低判成App错误或声音质量优劣。左/右与均值来自同一实录，可能改变目标和背景的混合，不等同未来ThinkPad的一支实体麦克风。channels.json保留左右/均值RMS、相关系数及导入缩放，可作为相消/电平诊断，不能称双耳空间能力评价。

实际文件原生44.1/48k均经真实生产导入到44.1，但不同来源不能作为单一采样率因果对照；同源16/48k重采样模拟另需冻结方案、控制电平/量化和对齐。没有报告未测的Windows捕获转换、真实设备延迟、分类率、SI-SDR、人工听觉或道路效果。正常App和阈值未改变。
'''
    (ROOT/'docs/JAPAN_INPUT_V055.md').write_text(text,encoding='utf-8');print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
