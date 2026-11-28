"""从实际状态生成中文结果/性能文档；未完成的试验只列进度，不填预期数值。"""
import csv,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def f(v,d=3):return '未测' if v is None else f'{float(v):.{d}f}'
def suites():
    rows=[];pending=[]
    for name in ('stability-v2','stability-passive-v3'):
        path=ROOT/'experiments'/name/'suite-status.json'
        if not path.exists():continue
        for r in read(path)['runs']:
            if 'summary'in r:rows.append((name,r['minutes'],r['summary']))
            else:pending.append(f"{name} / {r['minutes']}分钟：{r['status']}")
    return rows,pending
def main():
    out=ROOT/"research/historical-report-v02";out.mkdir(parents=True,exist_ok=True)
    long,pending=suites();tuning=read(ROOT/'experiments/tuning-v2/comparison.json')
    waits=[(p.parent.name,read(p))for p in sorted((ROOT/'experiments/wait-policy-v3').glob('*/summary.json'))]
    lines=['# 性能测试方法与真实数据','',
        '更新时间：2026-11-28（日本时间）。当前台式机Ryzen5 5600X、12逻辑处理器、约16GiB内存；不使用GPU。Java17.0.16、Python3.10.11、PyTorch1.13.1+cpu。原论文与本项目成绩分开。','',
        '## 时间预算和测量范围','',
        '| 输出帧数 | 音频时长/处理预算 | 加32帧前看后的算法等待量 |','|---:|---:|---:|',
        '|416|9.433107 ms|10.158730 ms|','|832（默认）|18.866213 ms|19.591837 ms|','|1664|37.732426 ms|38.458050 ms|','',
        '模型时间是Python step边界，含张量整理/原predict/输出视图校验；IPC时间包含模型时间，不可重复相加。模拟到达延迟、软件队列估计与真实ADC/DAC/耳机声学延迟不同。当前声学端到端未实测，字段保持null。','',
        '## 配置比较（400块/配置，非实时满速模型测试）','',
        '|线程|帧数|旧复制|MKLDNN|均值ms|P50|P95|P99|最大|RTF|超预算|',
        '|---:|---:|---|---|---:|---:|---:|---:|---:|---:|---:|']
    for r in tuning:lines.append('|'+ '|'.join(map(str,[r['threads'],r['block_frames'],r['legacy_copy'],r['mkldnn'],f(r['mean_ms']),f(r['p50_ms']),f(r['p95_ms']),f(r['p99_ms']),f(r['max_ms']),f(r['rtf']),r['misses']]))+'|')
    lines+=['','旧2线程416帧复制路径RTF约0.780；复用缓冲的832帧2线程约0.437。它减少单位音频的计算负担，但增加块等待，不能称端到端延迟同幅下降。关闭MKLDNN反而明显变慢，未采用。比较顺序/主机背景负载未严格随机控制，不能据小幅差异主张统计显著。最大数值差均通过1e-4阈值；权重不变。','',
        '## 恢复后的1分钟线程等待策略对照','',
        '|配置|均值ms|P99 ms|RTF|CPU均值（单核=100%）|超预算|模拟队列超限|全机CPU均值|','|---|---:|---:|---:|---:|---:|---:|---:|']
    for name,r in waits:lines.append(f"|{name}|{f(r['mean_ms'])}|{f(r['p99_ms'])}|{f(r['rtf'])}|{f(r['backend_cpu_mean_one_core_pct'],1)}%|{r['deadline_misses']}|{r['simulated_queue_overflow_events']}|{f(r['host_cpu_mean_fraction']*100,1)}%|")
    lines+=['','KMP_BLOCKTIME=0仅作用于Python子进程，不改系统环境或FRC。对照中CPU从约138%降到61%，计算延迟略升；16块协议回归比较0/200设置时输出逐值相同。4块模式更省CPU但算法等待更大，因此保留2块/832帧作为默认。此处只改变线程等待，不训练或修改网络。','',
        '## 长时间Java/Python真实通信测试','',
        '固定实录循环只占固定输入内存；输入序号递增、真实官方模型、有状态、静音、不打开物理设备。循环边界本身可能突变，这类耐久测试不作为自然实景音质连续性的证据。每次测试新建后端并加载一次权重，记录冻结JAR/源码哈希、退出码和逐块CSV。v2为旧等待策略，passive-v3为低空转策略。','',
        '|版本/分钟|完成块|均值ms|P50|P95|P99|最大|RTF|超预算块|','|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for name,m,r in long:lines.append(f"|{name}/{m}|{r['completed_blocks']}|{f(r['mean_ms'])}|{f(r['p50_ms'])}|{f(r['p95_ms'])}|{f(r['p99_ms'])}|{f(r['max_ms'])}|{f(r['rtf'])}|{r['deadline_misses']}|")
    lines+=['','|版本/分钟|丢请求块|协议错误/崩溃|模拟队列超限|最大积压ms|CPU均值/0.5秒峰值|RSS开始→结束MiB|全机CPU均值|','|---|---:|---:|---:|---:|---|---|---:|']
    for name,m,r in long:lines.append(f"|{name}/{m}|{r['dropped_blocks']}|{r['protocol_errors']}/{r['crashes']}|{r['simulated_queue_overflow_events']}|{f(r['max_backlog_ms'])}|{f(r['backend_cpu_mean_one_core_pct'],1)}% / {f(r['backend_cpu_peak_half_second_pct'],1)}%|{f(r['backend_rss_start']/1048576,1)}→{f(r['backend_rss_end']/1048576,1)}|{f(r['host_cpu_mean_fraction']*100,1)}%|")
    if pending:lines+=['','正在运行（不填预期成绩）：']+['- '+r for r in pending]
    lines+=['',
        '**v2的60分钟测试虽然请求全部完成、无崩溃，但发生729次虚拟队列容量超限，最大积压约1480ms，不能判为实时稳定通过。** 该轮全机CPU平均约49.9%，比30分钟约22.0%高；这与系统争用一致，但未记录所有进程，不能确定具体外部原因。后续低空转测试主机负载不同，不能把两轮差异全归因于一个参数。','',
        '模拟队列容量为六个处理块；没有物理声卡生产者，因此“零丢请求”不等于真实声卡零xrun。到达晚于1ms主要也含Windows定时器/调度误差；实际Live由音频读阻塞驱动，不能直接移用该字段。RSS受Windows工作集回收影响，下降不等于总内存释放；本轮没有凭RSS曲线断言完全无泄漏。','',
        '## 已查明的成本与保留问题','',
        '- 独立诊断中首次getCpuLoad耗时约443.66ms，getProcessCpuTime均值约0.0043ms。全机查询已移到独立采样线程。旧模拟脚本在主循环查全机CPU时出现343ms积压，修正后短测试约15.56ms；预热/线程变化也应计入条件差异。',
        '- PyTorch CPU profiler（30步，带探针，不能作普通延迟成绩）显示卷积及相关矩阵/归一化运算为主要计算成本；IPC额外开销相对小。5分钟测试最慢块的27.72ms中约27.51ms在模型step边界，不能仅通过管道优化解决。',
        '- 原生416帧仅9.43ms预算，偶发Windows抢占、后台竞争、运行时等待和分配成本会越界；合并块提供余量，但不是硬实时保证。未改系统优先级、电源策略、安全设置、模型结构或权重。','',
        '逐块复核见research/tail-analysis：旧60分钟2258个超预算块中2023个仅模型step边界就已超预算；超预算块平均约98.7%的IPC时间位于模型step，IPC减模型的全程均值约0.204ms。模型step也包含被系统抢占的等待，不能把这些时间全称为算子CPU计算。模型时间与同期全机CPU的描述性Pearson r约0.682，0.5秒CPU样本重复且时序自相关，不作显著性/因果结论。旧五轮CSV的块序号、输入帧序号和有限输出校验值连续检查通过；这不是物理声卡连续性或听感验证。`scripts/analyze_tail.py`可重算每分钟P99、负载/RSS曲线和最慢块。','',
        '复现：`Benchmark.cmd`默认1分钟；`Benchmark.cmd -Long -Include60`顺序1/5/15/30/60分钟；`backend/tune.py`生成模型配置矩阵。原始本地experiments保留；Git用research/data脱敏副本及research/tables、SVG/PNG，数字不改。','',
        '![配置比较](research/figures/cpu-configurations.png)','', '![长时测量](research/figures/stability-summary.png)']
    (out/'BENCHMARK.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    snr=list(csv.DictReader((ROOT/'experiments/study-v2/snr.csv').open(encoding='utf-8-sig')))
    result=['# 真实实验结果','',
        '更新时间：2026-11-28（日本时间）。所有下列数值来自保存的运行文件，不是演示数据或论文成绩。原始音频留本地，非敏感CSV/JSON经路径脱敏后备份到research/data。完整性能分布/资源表见BENCHMARK.md。','',
        '## 已完成','',
        '- 官方39.pt固定哈希加载、CPU推理、原forward/连续状态/多块合并数值对齐；没有训练或改权重。',
        '- Live/Test/Results界面、真实文件导入与官方AI、原音/输出波形和Welch频谱、历史结果、CSV/WAV保存。桌面验证未开启任何试听或麦克风。',
        '- 14段可追溯公开实录，120组标记为人工相加的混合、9段来源标注负样本、15种通道/采样率案例。',
        '- 1、5、15、30、60分钟真实IPC测试已全部完成；v2一小时的队列容量标准未通过，具体失败计数保留。新增低空转验证完成状态见下表及BENCHMARK。',
        '- 原目录和不同目录重新创建venv的安装均完成；发现并修复Windows编码问题。Java17 class major61；自动回归与日志见research/verification。','',
        '## 人工混合中的目标录音轨恢复','',
        '4条目标录音×5种背景×6种录音轨SNR，共120组；每组5秒。**目标轨含原现场背景，没有纯净警笛参考**。因此下表是整条源录音轨SI-SDR improvement，不能叫纯净日本警笛分离准确率。',
        '|已知录音轨SNR dB|20组均值SI-SDRi dB|','|---:|---:|']
    for level in (-10,-5,0,5,10,20):
        values=[float(r['component_reference_si_sdr_improvement_db'])for r in snr if int(r['snr_db'])==level]
        result.append(f"|{level}|{f(sum(values)/len(values))}|")
    result+=['','低SNR时对录音轨的指标改善，并不保证警笛一定可辨认；高SNR时指标明显变差，可能同时包含原背景被去除及警笛失真，需要盲听区分。原始目标、加入背景、混合、输出和逐块测量均保留。线性投影的能量/背景增益只是已知分量诊断，不是因果真值或主观质量分。','',
        '![录音轨指标](research/figures/source-component-snr.png)','',
        '## 无警笛来源标注样本','',
        '9段负样本的输出/输入RMS变化约-37.52至-10.48dB；风声2与交谈声残余较大，应优先听评。不将RMS当分类概率，不声称误报率为0。检出率/误报率需要人工核实的事件标准、分母及盲听结果，当前保持未测。','',
        '![负样本能量](research/figures/negative-output-energy.png)','',
        '## 麦克风兼容性：文件级证据','',
        '16/22.05/44.1/48/96kHz源文件均正确重采样至44.1kHz，再比较普通立体声、均值单声道复制、左侧复制，共15例。录音轨输出数值对通道变化更敏感；低采样率的带宽损失不能由复制声道补回。图中是同一模型输出的差值RMS，不是干净参考质量分。未获得真实耳位双耳警笛，不伪装为完成双耳硬件比较。','',
        '![输入兼容](research/figures/input-compatibility.png)','',
        '## 当前长时验证状态','',
        '|版本|分钟|运行完成|虚拟队列容量标准|','|---|---:|---|---|']
    for name,m,r in long:result.append(f"|{name}|{m}|是|{'满足（仍有尾延迟）'if r['simulated_queue_overflow_events']==0 else '不满足'}|")
    for item in pending:result.append('|'+item+'|—|运行中|未作结论|')
    result+=['','## 未验证与结论边界','',
        'ThinkPad X14、内置麦克风、3.5mm XM6/ANC、真实设备断连、与音乐共享播放、实际声压与声学端到端延迟仍待本人硬件验收。数字输出限制不等于耳机声压保证；模型不是道路安全保障。','',
        '本项目可作为室内研究原型使用，但没有证明可靠检出日本救护车，更没有证据优于Semantic Hearing。原论文、来源、许可、研究问题和后续计划分别见RESEARCH.md、DATASET.md、TODO.md、MIGRATION.md。']
    (out/'RESULTS.md').write_text('\n'.join(result)+'\n',encoding='utf-8')
    print('Updated BENCHMARK.md and RESULTS.md from actual saved measurements')
if __name__=='__main__':
    import sys
    if '--legacy' in sys.argv:main()
    else:print('Legacy v0.2 generator: no current documents changed. Use expanded_docs.py and current FINAL_REPORT.md. Explicit --legacy writes only research/historical-report-v02.')
