"""Export known-source phase/core-pipeline measurements without changing stage1."""
from pathlib import Path
import csv,hashlib,json,shutil
ROOT=Path(__file__).resolve().parents[1]
def j(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    phase=ROOT/'experiments/window-phase-v051';p=j(phase/'summary.json');assert p['passed']
    for source in j(phase/'sources.json'):
        if sha(ROOT/source['file'])!=source['sha256']:raise RuntimeError('Registered recording changed')
    for key,name in [('current_backend_source_sha256','java/src/lab/WarningBackend.java'),('window_buffer_sha256','java/src/lab/WarningWindowBuffer.java')]:
        if sha(ROOT/name)!=p[key]:raise RuntimeError('Phase results are for another window implementation')
    dest=ROOT/'research/data/window-phase-v051';dest.mkdir(parents=True,exist_ok=True)
    for name in ('summary.json','sources.json','official-oracle.csv','phase-cases.csv','phase-windows.csv','stage1-siren.csv','current-siren.csv','stage1-horn.csv','current-horn.csv'):shutil.copyfile(phase/name,dest/name)
    component=phase/'component-self-test/summary.json'
    if component.exists():shutil.copyfile(component,dest/'component-self-test.json')
    streams=[]
    for folder in sorted((ROOT/'experiments').glob('detection-pipeline-v051-*')):
        if not (folder/'summary.json').exists()or not j(folder/'research-policy.json').get('public_export_allowed'):continue
        result=j(folder/'summary.json');provenance=j(folder/'provenance.json')
        for name in ('java/src/lab/WarningWindowBuffer.java','java/src/lab/WarningBackend.java','java/src/lab/WarningState.java','java/src/lab/WarningAudio.java','java/src/lab/DetectionPipelineStability.java'):
            if sha(ROOT/name)!=provenance[name]:
                candidates=[ROOT/'research/source-snapshots/v051-pipeline-smoke'/name,ROOT/'research/source-snapshots/v051-window-core'/name]
                if not any(saved.is_file()and sha(saved)==provenance[name]for saved in candidates):raise RuntimeError('Measured stream core differs without an exact preserved source: '+name)
        out=ROOT/'research/data'/folder.name;out.mkdir(parents=True,exist_ok=True)
        for name in ('summary.json','provenance.json','windows.csv','input-clock.csv','system-cpu.csv'):
            if (folder/name).exists():shutil.copyfile(folder/name,out/name)
        streams.append((folder,result))
    long=[x for x in streams if x[1]['duration_seconds']==900]
    if not long:raise RuntimeError('15-minute test is not complete; do not publish a success claim')
    folder,s=long[-1];assert s['passed']
    import matplotlib;matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    rows=list(csv.DictReader((phase/'phase-cases.csv').open(encoding='utf-8-sig')))
    fig,axes=plt.subplots(1,3,figsize=(13,3.8),layout='constrained')
    for ax,key,label in zip(axes,('japan_kyoto','car_horn1','horn_short_534926'),('Kyoto siren source','ESC car horn source','0.282 s horn candidate')):
        for version,style in [('stage1','o--'),('current','s-')]:
            group=[x for x in rows if x['source']==key and x['version']==version];ax.plot([float(x['source_position_offset_ms'])for x in group],[float(x['target_max_score'])for x in group],style,label=version)
        ax.axhline(.35,color='gray',ls=':');ax.set(title=label,xlabel='Artificial insertion offset (ms)',ylabel='Maximum raw target score',ylim=(0,1));ax.grid(alpha=.2);ax.legend()
    fig.suptitle('36 timing conditions from 3 sources · NOT detection accuracy');fig.savefig(ROOT/'research/figures/detection-v051-phase.png',dpi=180);plt.close(fig)
    clocks=list(csv.DictReader((folder/'input-clock.csv').open()));late=sorted(float(x['late_ms'])for x in clocks)
    fig,ax=plt.subplots(figsize=(7,3.5),layout='constrained');ax.plot(late,[(i+1)/len(late)for i in range(len(late))]);ax.set_xscale('log');ax.set(title='Input delivery lateness, INCLUDING inline telemetry · 15 min',xlabel='Lateness (ms, logarithmic)',ylabel='Cumulative fraction');ax.grid(alpha=.2);fig.savefig(ROOT/'research/figures/detection-v051-wakeup.png',dpi=180);plt.close(fig)
    first=[x for x in clocks if float(x['actual_elapsed_ms'])<=60000]
    fig,ax=plt.subplots(figsize=(10,3.2),layout='constrained');ax.plot([float(x['actual_elapsed_ms'])/1000 for x in first],[float(x['pcm_music_factor'])for x in first]);ax.set(title='Actual silent PCM music factor · first 60 s of 15 min test',xlabel='Measured software clock (s)',ylabel='PCM factor / baseline',ylim=(.45,1.05));ax.grid(alpha=.2);fig.savefig(ROOT/'research/figures/detection-v051-music.png',dpi=180);plt.close(fig)
    model=s['model_ms'];software=s['software_window_ms'];wake=s['actual_input_wakeup_late_ms'];system=s.get('system_cpu_all_cores_pct',{})
    text=f'''# v0.5.1 静音核心15分钟验证

冻结JAR和worker/source SHA见research/data/{folder.name}/provenance.json。当前Ryzen 5 5600X / Windows / YAMNet CPU，不是ThinkPad。窗口/状态/音乐核心完成后，文件尾补零及GUI EOF排序改动另外回归，不能把本表当作整个最新GUI/COM/声卡测试。

实录来源是同一5秒ESC录音循环，属于人工连续输入，不增加独立来源数量。另有3秒smoke；没有重复旧1/5min。

|项目|实测|
|---|---|
|输入帧 / 20ms输入块|{s['input_frames']} / {s['input_ticks']}|
|完成 / 提交 / 跳过|{s['completed']} / {s['offered']} / {s['skipped']}|
|实际结果行|{s['observed_result_rows']}|
|模型平均 / P50 / P95 / P99 / 最大(ms)|{model['mean']:.3f} / {model['p50']:.3f} / {model['p95']:.3f} / {model['p99']:.3f} / {model['max']:.3f}|
|软件窗口平均 / P99 / 最大(ms)|{software['mean']:.3f} / {software['p99']:.3f} / {software['max']:.3f}|
|模型RTF / 超480ms窗口|{s['model_rtf']:.5f} / {s['model_over_480ms']}|
|实际唤醒迟到平均 / P99 / 最大(ms)|{wake['mean']:.3f} / {wake['p99']:.3f} / {wake['max']:.3f}|
|迟到超过20ms的输入块|{s['input_ticks_late_over_20ms']}|
|Python后端CPU均值 / 峰值(单核%)|{s['backend_cpu_mean_one_core_pct']:.3f} / {s['backend_cpu_peak_one_core_pct']:.3f}|
|Java CPU(含CSV、单核%)|{s['java_cpu_one_core_pct_including_csv']:.3f}|
|系统全部核心CPU均值(%)|{system.get('mean',float('nan')):.3f}|
|Python RSS首 / 末 / 峰(MiB)|{s['backend_rss_first']/1048576:.3f} / {s['backend_rss_last']/1048576:.3f} / {s['backend_rss_peak']/1048576:.3f}|
|Java堆首 / 末 / 峰(MiB)|{s['java_heap_first']/1048576:.3f} / {s['java_heap_last']/1048576:.3f} / {s['java_heap_peak']/1048576:.3f}|
|实际警告激活 / 静音提示请求|{s['actual_warning_activations']} / {s['silent_cue_requests']}|
|实际处理音乐PCM帧|{s['music_pcm_frames']}|
|音乐增益最小 / 最大 / 最终恢复|{s['music_factor_min']:.3f} / {s['music_factor_max']:.3f} / {s['music_restored_after_stop']}|
|物理mic / 输出 / 实际提示播放|false / false / {s['physical_cues_played']}|

此表不是准确率或声学响应。Java堆不是Java RSS，不能加上Python RSS冒称整机App总内存。系统CPU含其他桌面任务，仅保存汇总而非逐点原始值；Java/模型预热、GC与桌面负载也使其不能直接当作旧版同负载性能配对。短期内存变化不能证明永远无泄漏。

旧maximum_input_schedule_lag_ms漏掉睡眠后的迟到；本轮每20ms原始点保存input-clock.csv。历史键actual_input_wakeup_late_ms实际包含生产者工作、遥测和调度，不能只归因Windows睡眠唤醒。系统计时分辨率未修改。软件窗口不含完整GUI派发、设备和传播，不等同实际提示响应。

**15分钟的passed仅表示处理完整性，不表示所有实时deadline通过：34个输入块迟到超过20ms，最大571.873ms。** 最大值发生在第51块，紧随第50块的首次系统CPU读取；后续独立新JVM对照证实读取API本身可耗时约0.55秒。它污染了此测试工具的输入时钟，不能把它直接当原App或操作系统的固有延迟。原15分钟结果保留，不改成修复后成绩。

当时整机CPU观测均值约51%，不是受控空闲条件。Python RSS下降不能称作内存优化；没有采集GC/分页根因，不能据此证明原因或长期无泄漏。

![实际唤醒迟到](../research/figures/detection-v051-wakeup.png)

![真实静音PCM包络](../research/figures/detection-v051-music.png)

窗口与短声音的36个官方对照、36人工位置条件见DETECTION_WINDOWS_V051.md及research/data/window-phase-v051。未改阈值来改善表面结果，未训练或改模型。
'''
    (ROOT/'docs/DETECTION_PIPELINE_V051.md').write_text(text,encoding='utf-8')
    snapshot=ROOT/'research/source-snapshots/v051-window-core';snapshot.mkdir(exist_ok=True)
    paths=['java/src/lab/WarningWindowBuffer.java','java/src/lab/WarningBackend.java','java/src/lab/WarningState.java','java/src/lab/WarningAudio.java','java/src/lab/DetectionPipelineStability.java','backend/detection_worker.py','scripts/audit_detection_windows.py']
    hashes={}
    for name in paths:
        target=snapshot/name
        if target.exists():hashes[name]=sha(target);continue
        target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/name,target);hashes[name]=sha(target)
    if not (snapshot/'manifest.json').exists():(snapshot/'manifest.json').write_text(json.dumps(dict(scope='Measured core source; GUI/EOF file changes are validated separately',measured_jar_sha256=j(folder/'provenance.json')['build/SemanticSirenLab.jar'],files=hashes),indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(passed=s['passed'],duration_seconds=900,completed=s['completed'],skipped=s['skipped'],model_ms=model,wakeup_ms=wake,exported_directory=folder.name)))
if __name__=='__main__':main()
