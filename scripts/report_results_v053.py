"""Evidence-only stage report: completed long run and frozen new-source control."""
import csv,hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
LONG='detection-pipeline-v053-3600s-1795893840032'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def copy(a,b):
    b.parent.mkdir(parents=True,exist_ok=True)
    if b.exists():
        if sha(a)!=sha(b):raise RuntimeError('Immutable previous export differs')
    else:shutil.copyfile(a,b)
def main():
    run=ROOT/'experiments/new-source-float-v053';s=read(run/'summary.json');protocol=read(run/'protocol.json');sources=read(run/'sources.json')
    if not s['complete'] or read(run/'research-policy.json')['public_export_allowed'] is not True or s['physical_audio_opened']:raise RuntimeError('Incomplete/unapproved source control')
    for name,digest in protocol['hashes'].items():
        if sha(ROOT/name)!=digest:raise RuntimeError('Measured source/protocol dependency changed: '+name)
    for source in sources:
        if sha(ROOT/source['file'])!=source['sha256'] or source['previously_used_source_group']:raise RuntimeError('Source changed or earlier group included')
    dest=ROOT/'research/data/new-source-float-v053'
    for name in ('protocol.json','sources.json','summary.json','windows.csv','environment.json'):copy(run/name,dest/name)
    snapshot=ROOT/'research/source-snapshots/v053-new-source-control'
    for name,digest in protocol['hashes'].items():
        # Model pointer stays metadata in the study; no ignored runtime is copied as source.
        if name.startswith('.runtime/'):continue
        copy(ROOT/name,snapshot/name)
    with (run/'windows.csv').open(encoding='utf-8') as f:rows=list(csv.DictReader(f))
    if len(rows)!=750:raise RuntimeError('Expected750 source windows')
    import numpy as np
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(1,2,figsize=(10,4),layout='constrained')
    for target in ('siren','horn'):axes[0].scatter([float(r['keras_'+target+'_score']) for r in rows],[float(r['litert_'+target+'_score']) for r in rows],s=7,alpha=.4,label=target)
    axes[0].plot([0,1],[0,1],'k--',lw=.6);axes[0].set(xlabel='Original Keras score',ylabel='Isolated original-graph LiteRT score',title='750 paired windows; not accuracy');axes[0].legend()
    fields=['keras_ms','litert_model_ms','litert_roundtrip_ms'];axes[1].boxplot([[float(r[k]) for r in rows] for k in fields]);axes[1].set_xticks([1,2,3],['Keras','Float LiteRT','Lite IPC roundtrip']);axes[1].set(ylabel='Actual call (ms)',title='Alternating calls, CPU1 each, one session');fig.savefig(ROOT/'research/figures/new-source-float-v053.png',dpi=160);plt.close(fig)
    # A listening inventory points to existing licensed files. It does not fabricate separated audio.
    by_source={r['id']:[w for w in rows if w['source_id']==r['id']] for r in sources};chosen=[];used=set()
    for category,target in [('siren','siren'),('car_horn','horn')]:
        possible=[c for c in sources if c['category']==category];possible.sort(key=lambda c:max(float(w['keras_'+target+'_score']) for w in by_source[c['id']]))
        for direction,sequence in [('lower-scoring source-label candidate',possible),('higher-scoring source-label candidate',reversed(possible))]:
            for c in sequence:
                if c['source_group'] not in used:chosen.append((c,direction));used.add(c['source_group']);break
    for category in ('engine','wind','rain'):
        possible=[c for c in sources if c['category']==category and c['source_group'] not in used]
        if possible:c=max(possible,key=lambda c:max(max(float(w['keras_siren_score']),float(w['keras_horn_score'])) for w in by_source[c['id']]));chosen.append((c,'candidate background with highest observed warning score; not verified false alarm'));used.add(c['source_group'])
    inventory=[]
    for c,why in chosen:inventory.append({'source_id':c['id'],'source_group':c['source_group'],'local_audio_file':c['file'],'sha256':c['sha256'],'category_metadata':c['category'],'selection':why,'maximum_keras_siren_score':max(float(w['keras_siren_score']) for w in by_source[c['id']]),'maximum_keras_horn_score':max(float(w['keras_horn_score']) for w in by_source[c['id']]),'author':c['author'],'source_url':c['original_url'],'dataset_license':c['dataset_license'],'source_license':c['source_license'],'human_listened':False,'semantic_success_or_failure_verified':False,'ai_separated_audio_exists':False})
    (dest/'listening-inventory.json').write_text(json.dumps({'scope':'Score-selected candidates for future indoor listening; no playback performed. Annotators should label without looking at scores. Classification produces no separated audio.','items':inventory},indent=2,ensure_ascii=False),encoding='utf-8')
    long=read(ROOT/'research/data'/LONG/'summary.json');old=read(ROOT/'research/data/detection-pipeline-v052-1800s-1795875723845/summary.json');analysis=read(ROOT/'research/data'/LONG/'clock-analysis.json')
    text='''# v0.5.3 真实性能与数值控制结果

60分钟实际Java17/原图浮点LiteRT核心完成，没有使用麦克风或播放设备。默认Keras保持，39.pt旧代码/模型/成果仍保留。该测试是同一5秒已许可录音人工循环，不是独立场景或声学实测。

|指标|此前Keras核心30min|本轮原图LiteRT核心60min|
|---|---:|---:|
'''
    pairs=[('实际Java运行时',old['java_runtime'],long['java_runtime']),('完成/提供/跳过',f"{old['completed']}/{old['offered']}/{old['skipped']}",f"{long['completed']}/{long['offered']}/{long['skipped']}")]
    for label,key in [('模型平均ms','mean'),('模型P50ms','p50'),('模型P95ms','p95'),('模型P99ms','p99'),('模型最大ms','max')]:pairs.append((label,f"{old['model_ms'][key]:.6f}",f"{long['model_ms'][key]:.6f}"))
    pairs += [('模型计算RTF',f"{old['model_rtf']:.6f}",f"{long['model_rtf']:.6f}"),('软件窗口平均ms',f"{old['software_window_ms']['mean']:.6f}",f"{long['software_window_ms']['mean']:.6f}"),('输入迟到平均ms',f"{old['actual_input_wakeup_late_ms']['mean']:.6f}",f"{long['actual_input_wakeup_late_ms']['mean']:.6f}"),('输入迟到最大ms',f"{old['actual_input_wakeup_late_ms']['max']:.6f}",f"{long['actual_input_wakeup_late_ms']['max']:.6f}"),('输入>20ms/总点',f"{old['input_ticks_late_over_20ms']}/{old['input_ticks']}",f"{long['input_ticks_late_over_20ms']}/{long['input_ticks']}"),('后端CPU平均/峰值单核%',f"{old['backend_cpu_mean_one_core_pct']:.4f}/{old['backend_cpu_peak_one_core_pct']:.4f}",f"{long['backend_cpu_mean_one_core_pct']:.4f}/{long['backend_cpu_peak_one_core_pct']:.4f}"),('Java CPU单核%',f"{old['java_cpu_one_core_pct_including_csv']:.4f}",f"{long['java_cpu_one_core_pct_including_csv']:.4f}"),('提示请求/实际播放',f"{old['silent_cue_requests']}/{old['physical_cues_played']}",f"{long['silent_cue_requests']}/{long['physical_cues_played']}")]
    for label,a,b in pairs:text+=f'|{label}|{a}|{b}|\n'
    text+=f"\n本轮后端RSS首/末/观察峰值：{long['backend_rss_first']/1048576:.3f}/{long['backend_rss_last']/1048576:.3f}/{long['backend_rss_peak']/1048576:.3f}MiB；Java堆首/末/观察峰值：{long['java_heap_first']/1048576:.3f}/{long['java_heap_last']/1048576:.3f}/{long['java_heap_peak']/1048576:.3f}MiB。不能由首末差单独证明无泄漏。GC聚合{long['java_gc_count_during_input']}次/{long['java_gc_time_ms_during_input']}ms，通知无丢失/畸形。系统全核CPU均值/峰值{long['system_cpu_all_cores_pct']['mean']:.3f}/{long['system_cpu_all_cores_pct']['max']:.3f}%，包括已记录的编译、离屏无模型测试、数据下载、Git及其他Windows背景负载，不是完整GUI/COM应用CPU或ThinkPad成绩。\n"
    text+='''
上表同时改变运行时、模型执行库、等待方式和时长，后台负载也不同；它是保留的实际观察，不是严格配对的加速百分比试验。Java17 park时钟多数有约0–16ms粒度，平均迟到高于此前Java25；模型更快不表示所有实时期限更好。两次>20ms的前次维护分别仅0.0065/0.0061ms、前次输入处理0.0117/0.0120ms；在JMX毫秒时间±1ms范围未发现GC重叠。不能据此确定Windows调度的根因。输入完整性通过与所有20ms期限通过分开，后者本轮为false。

音乐真实静音PCM倍率范围0.5–1.0，停止后恢复；模型无>480ms调用。执行JAR1306dcb78fd2、16项源码快照、原始180000时钟点、7498模型窗、3600系统CPU采样及GC通知均保存。由历史源码加测量覆盖重建76个class，与实际JAR全部字节相同。

'''
    text+=f'![实际60min数据](../research/figures/{LONG}.png)\n\n'
    text+=f"## 仅新来源的独立运行时对照\n\n75个新来源片段/65个来源ID组，750窗，其中75尾窗含明确人工补零；不包含旧项目来源组。先冻结协议/源码和输入，再分别调用原官方Keras和隔离LiteRT2.4.1，交替顺序且不并行推理。本次全521类最大差{s['maximum_all521_error']:.12f}，固定1e-4容差通过；超容差窗{s['windows_over_tolerance']}，两警告类0.35判定改变{s['target_threshold_035_changes']}。Siren最大差{s['maximum_siren_error']:.12f}、Horn最大差{s['maximum_horn_error']:.12f}。这不是分类准确率，也不是所有未来输入的位级保证。\n\n"
    text+='|调用|平均/P50/P95/P99/最大ms|\n|---|---|\n'
    for key in ('keras_ms','litert_model_ms','litert_roundtrip_ms'):
        t=s['timing_ms'][key];text+=f"|{key}|{t['mean']:.3f}/{t['p50']:.3f}/{t['p95']:.3f}/{t['p99']:.3f}/{t['max']:.3f}|\n"
    text+='''
此对照使用生产导入的缩放/单声道复制/PCM16量化路径；单个源已验证生产脚本和内存准备的WAV字节及PCM完全一致。复制双声道不是双耳录音。类别元数据不提供独立事件边界，背景也未人工核实无目标，所以没有检出率、漏报率或误报率；无干净独立参考，不算SI-SDR。全部实际输出是分类分数，不伪造“AI提取音频”。

![新来源配对结果](../research/figures/new-source-float-v053.png)

research/data/new-source-float-v053保存协议/源表/750窗原CSV/环境；每源完整521分数checkpoint留本地以便恢复和复核，没有上传模型或音频。listening-inventory.json列出7个分数选择的后续试听候选及现有文件位置，并未称其为人工确认的成功/失败案例，没有播放。旧兼容前端数学失败和量化移动候选大分歧全部保留，未更改容差或切换默认Keras。

新App块末时钟/过期UI分数保护、完整可见四页及最终包另行验证；本页的60min是冻结核心，不冒充之后所有UI改动的长测。实际mic/耳机/Spotify浏览器/声压/声学响应、ThinkPad和Android仍待条件。
'''
    (ROOT/'docs/DETECTION_RESULTS_V053.md').write_text(text,encoding='utf-8');print(json.dumps({'long_run_windows':long['completed'],'new_source_control_windows':s['windows'],'new_source_numerical_pass':s['numerical_tolerance_passed'],'listening_candidates':len(inventory),'audio_or_model_exported':False}))
if __name__=='__main__':main()
