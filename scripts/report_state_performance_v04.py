"""Measured cold-state, lookahead and CPU-profile follow-up. No fabricated hardware/listening data."""
import csv,json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def rows(p):
    with p.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def savefig(fig,name):
    folder=ROOT/'research/figures/v04';folder.mkdir(exist_ok=True);fig.tight_layout();fig.savefig(folder/(name+'.png'),dpi=170);fig.savefig(folder/(name+'.svg'));plt.close(fig)
def main():
    prior=ROOT/'experiments/priming-audit-v04';aware=ROOT/'experiments/priming-lookahead-v04';p=load(prior/'summary.json');a=load(aware/'summary.json');assert p['complete'] and a['complete'] and a['all_passed']
    records=rows(prior/'priming.csv');names=list(dict.fromkeys(r['source'] for r in records));table=[]
    for name in names:
        by={r['mode']:r for r in records if r['source']==name};cold=by['cold'];warm=by['official_forward_same_history'];reset=by['reset_after_history']
        table.append(dict(source=name,target=cold['target'],cold_rms_gain_db=float(cold['event_rms_gain_db']),official_history_rms_gain_db=float(warm['event_rms_gain_db']),reset_rms_gain_db=float(reset['event_rms_gain_db']),cold_component_si_sdr_db=float(cold['event_si_sdr_db']),history_component_si_sdr_db=float(warm['event_si_sdr_db']),cold_component_snr_db=float(cold['event_snr_db']),history_component_snr_db=float(warm['event_snr_db'])))
    bg=rows(aware/'background-energy.csv');fig,axes=plt.subplots(1,2,figsize=(13,5));x=np.arange(len(table));w=.26
    for mode,label,color in [('cold_rms_gain_db','Cold','#597ea8'),('official_history_rms_gain_db','Official aligned silence history','#2a967b'),('reset_rms_gain_db','History then reset','#d5a04a')]:
        offset={'cold_rms_gain_db':-w,'official_history_rms_gain_db':0,'reset_rms_gain_db':w}[mode];axes[0].bar(x+offset,[r[mode] for r in table],w,label=label,color=color)
    axes[0].set_xticks(x,[r['source'] for r in table],rotation=70,ha='right',fontsize=7);axes[0].set_ylabel('Output/input RMS gain in fixed event interval (dB)');axes[0].set_title('Model state control; not clean natural-target truth');axes[0].legend(fontsize=7)
    labels=[r['source']+' / '+r['target']+' / '+r['mode'] for r in bg];axes[1].barh(labels,[float(r['output_input_rms_db']) for r in bg],color=['#bd6c49' if 'primed' in r['mode'] else '#597ea8' for r in bg]);axes[1].tick_params(axis='y',labelsize=7);axes[1].set_xlabel('Output/input RMS (dB), more negative = less output');axes[1].set_title('Background-energy tradeoff; NO semantic FPR claim');savefig(fig,'state-history-and-background')
    performance=[]
    for family in ('pipeline-profiles-v04','pipeline-extra-v04-r1'):
        suite=ROOT/'experiments'/family;status=load(suite/'suite-status.json');assert status['complete'] and status['source_unchanged_during_run']
        for path in sorted(suite.glob('*/summary.json')):
            d=load(path);performance.append(dict(case=path.parent.name,family=family,targets=d['targets'],independent=d['independent'],block_frames=d['block_frames'],threads=d['threads'],seconds=d['seconds'],mean_ms=d['mean_ms'],p50_ms=d['p50_ms'],p95_ms=d['p95_ms'],p99_ms=d['p99_ms'],max_ms=d['max_ms'],rtf=d['rtf'],deadline_misses=d['deadline_misses'],queue_overflows=d['simulated_queue_overflow_events'],dropped_blocks=d['dropped_blocks'],backend_cpu_one_core_pct=d['backend_cpu_mean_one_core_pct'],backend_peak_cpu_one_core_pct=d['backend_cpu_peak_half_second_pct'],backend_rss_peak=d['backend_rss_peak'],java_cpu_one_core_pct=d['java_cpu_mean_one_core_pct'],host_cpu_mean_fraction=d['host_cpu_mean_fraction']))
    folder=ROOT/'research/tables/v04';folder.mkdir(exist_ok=True)
    for name,data in [('state-history-comparison.csv',table),('extraction-performance18.csv',performance)]:
        with (folder/name).open('w',newline='',encoding='utf-8-sig') as f:w=csv.DictWriter(f,list(data[0]));w.writeheader();w.writerows(data)
    fig,axes=plt.subplots(2,1,figsize=(13,8));xx=np.arange(len(performance));labels=[r['case'] for r in performance]
    axes[0].bar(xx,[r['rtf'] for r in performance],color=['#c9744c' if r['rtf']>=1 else '#398f83' for r in performance]);axes[0].axhline(1,color='black',ls='--');axes[0].set_ylabel('IPC compute RTF');axes[0].set_title('18 paced 30-second configurations; sequential host loads vary');axes[0].set_xticks(xx,labels,rotation=65,ha='right',fontsize=7)
    axes[1].bar(xx,[r['backend_cpu_one_core_pct'] for r in performance]);axes[1].set_ylabel('Backend CPU % (100 = one core)');axes[1].set_xticks(xx,labels,rotation=65,ha='right',fontsize=7);savefig(fig,'cpu-profiles18')
    t=load(ROOT/'experiments/thread-quality-v04/summary.json');assert t['complete'] and t['all_passed']
    summary=dict(complete=True,state_controls=p,lookahead_control=a,background_energy=bg,performance_configurations=len(performance),thread_equivalence=t,default_history_enabled=False,live_history_enabled=False,physical_audio_verified=False,human_listening_performed=False)
    (ROOT/'research/state-performance-v04-summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    text='''# v0.4 起始状态与性能对照

此表来自真实文件和固定官方39.pt，未训练、改权重/网络或听审。所用自然录音参考包含环境声，指标表示录音组件恢复，不是认证净目标。原始CSV及失败全部保留。

## 起始状态是部分喇叭失败的重要因素

首次72条件前缀/电平实验发现，部分喇叭加约2秒数字静音历史后明显恢复。后续9源固定2秒对照：保留历史时改变输出，随后reset则逐样本回到冷启动（最大差0）。原始官方forward在相同历史下也有恢复，排除了该现象仅来自App播放器增益的解释。

|参考|目标|冷启动RMS增益 dB|官方相同历史 dB|冷启动组件SI-SDR dB|有历史组件SI-SDR dB|
|---|---|---:|---:|---:|---:|
'''
    text+='\n'.join(f"|{r['source']}|{r['target']}|{r['cold_rms_gain_db']:.3f}|{r['official_history_rms_gain_db']:.3f}|{r['cold_component_si_sdr_db']:.3f}|{r['history_component_si_sdr_db']:.3f}|" for r in table)
    text+=f'''

不是所有源都改善：例如某京都录音SI-SDR略降，某喇叭即使有历史仍较差。2秒由两个发现案例后提出，其余源只是未用来选择前缀的探索控制，不是独立盲测或总体统计证据。后续仍需有独立来源的确认和本人听审。

## 前看边界不能漏掉

直接用全零窗口预填充，与“整段前置静音再运行官方forward”有8/9组未达到1e-4容差，失败保留。原因控制：最后一个历史窗口需要读取真实事件的前32帧前看；补齐后9组全部通过，最大差{a['max_abs_error']:.9g}。这与先前文件末尾补零问题不同，不能混为同一修复。

## 背景漏出是实际代价

数字全零输入在冷/有历史时都输出零，但这不证明现场无误报。高斯控制没有插入目标源；雨声只按来源类别标注、没有人工确认绝无远处警笛。两者均只报告输出能量：人工历史可能让喇叭条件下的高斯/雨声输出增加约10dB。不是“误报率”，未断言输出听起来像喇叭。见background-energy.csv和图。

因此新增的是**默认关闭、只限Test/Experiment文件研究**的人工静音历史选项，不是实际录到的前史，也不应用到Live。会改变初始化状态，可能增加背景漏出；预填充计算时间与帧数单列，并计入文件处理RTF。标准流式性能按钮不测这个文件模式。不能因部分源变响就宣称整体提取质量解决。

## CPU配置比较

18配置各30秒，使用同一冻结benchmark JAR；12基线配置和6新增CPU线程控制顺序执行。全为静音文件模拟，不是声卡或音乐播放测试。主机背景负载不是完全恒定，微小差异不作单因素因果结论；CPU百分比100代表一个核心，不是整机百分比，也不是瓦特。

|配置|帧|线程|均值 ms|P99 ms|RTF|超预算|模拟队列超限|丢块|后端CPU%单核|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
'''
    text+='\n'.join(f"|{r['case']}|{r['block_frames']}|{r['threads']}|{r['mean_ms']:.3f}|{r['p99_ms']:.3f}|{r['rtf']:.3f}|{r['deadline_misses']}|{r['queue_overflows']}|{r['dropped_blocks']}|{r['backend_cpu_one_core_pct']:.1f}|" for r in performance)
    text+=f'''

1/2线程21组逐样本对照全部通过，最大差{t['max_abs_error']:.9g}。832/1等并未全面优于现有配置，因此没有为了“优化成绩”盲改默认档。双目标独立416仍积压，1664/1保留较低CPU占用与余量，但块等待更长；1664/2更快时也更耗CPU。ThinkPad应先静音复测，不依赖台式机结论。Low Power是CPU资源档名称，未测功耗。

某额外配置脚本首轮因相对路径检查失败，在启动任何模型测试前退出；原失败目录保留，新目录r1修复后才完成6配置。不把脚本错误算推理崩溃，也不掩盖失败。

## 后续

当前文件研究没有人工聆听/真实净自然参考/真双耳/实际声学延迟，因此不报分类准确率、漏检率或误报率。新的1/5/15/30分钟与受控CPU负载测试须使用冻结新JAR，完成前不得把旧成绩冒充新成绩。不要并发AI研究影响稳定性测量。
'''
    (ROOT/'docs/STATE_PERFORMANCE_V04.md').write_text(text,encoding='utf-8');print('Generated measured state/background/profile tables and figures')
if __name__=='__main__':main()
