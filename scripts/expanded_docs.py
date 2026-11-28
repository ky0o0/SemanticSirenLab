"""Refresh clearly bounded current-result sections; preserve all historical baselines."""
import json,csv
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def update(name,text):
    file=ROOT/name;old=file.read_text(encoding='utf-8');begin='<!-- EXPANDED_RESULTS_BEGIN -->';end='<!-- EXPANDED_RESULTS_END -->'
    if begin in old:old=old[:old.index(begin)]+old[old.index(end)+len(end):]
    first,rest=old.split('\n',1);file.write_text(first+'\n\n'+begin+'\n'+text+'\n'+end+'\n'+rest.lstrip('\n'),encoding='utf-8')
def main():
    profile=ROOT/'experiments/pipeline-profiles-v1';rows={p.parent.name:json.loads(p.read_text()) for p in profile.glob('*/summary.json')}
    lines=['## 多目标CPU扩展（2026-11-28）','',
      '本轮采用项目JDK25.0.5.1编译/运行，class61兼容Java17；另已在不同目录以17.0.16执行模型/辅助模块/布局。主机仍是Ryzen5 5600X，不是ThinkPad。21个30秒输入对照使用冻结JAR及7个源码SHA，源码全程不变；顺序执行，主机背景负载会变化，不据单轮差异推断因果。',
      '', '| 目标/档位 | 帧/线程 | IPC均值 | P50 | P95 | P99 | 最大 ms | RTF | 超预算/块数 | 模拟队列超限 |', '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for key in ('low_latency_siren','balanced_siren','low_power_siren','low_latency_three_independent','balanced_three_independent','low_power_three_independent'):
        r=rows[key];lines.append(f"|{key}|{r['block_frames']}/{r['threads']}|{r['mean_ms']:.3f}|{r['p50_ms']:.3f}|{r['p95_ms']:.3f}|{r['p99_ms']:.3f}|{r['max_ms']:.3f}|{r['rtf']:.3f}|{r['deadline_misses']}/{r['completed_blocks']}|{r['simulated_queue_overflow_events']}|")
    lines+=['','三目标=警笛/喇叭提取+铃识别，铃不进入分离波形。独立双目标需要两次模型调用。分类异步处理975ms上下文/480ms步进，计算时间不是窗口等待；铃独选时提取RTF为空。Low Power仅是1664帧/1线程资源档，功耗未测。',
      '', 'IPC包括模型时间；CSV的loop_ms另含分类入队。块等待+32帧前看分别为10.159/19.592/38.458ms，之后还需调度、IPC和设备链路。`algorithm_block_lookahead_ms`是算法等待量，不是声学端到端。虚拟队列按6块容量计数；退出码0不意味着满足实时容量。`dropped_blocks=0`表示请求已处理，不抹掉积压/超限。',
      '', 'CPU按单逻辑核100%报告，可能超过100%。RSS是稳态进程采样，未覆盖全部加载峰值；图中各模块峰值之和不是同时总峰值，Java堆另计。原始逐块数据在experiments/pipeline-profiles-v1，脱敏版在research/data，完整21行表及图在research/tables/module-profiles.csv和research/figures/module-profiles。']
    long=ROOT/'experiments/module-stability-v1';state=json.loads((long/'suite-status.json').read_text());lines+=['','### 新模块长测（只列已完成项）','','| 场景 | 输入秒 | 块数 | IPC均值/P99 ms | 超预算 | 队列超限 | 丢请求/协议/崩溃 |','|---|---:|---:|---:|---:|---:|---|']
    for c in state['cases']:
        p=long/c['case']/'summary.json'
        if not c['complete'] or not p.exists():continue
        r=json.loads(p.read_text());lat=f"{r['mean_ms']:.3f}/{r['p99_ms']:.3f}" if r['mean_ms'] is not None else '不适用（仅分类）';lines.append(f"|{c['case']}|{r['seconds']:.0f}|{r['completed_blocks']}|{lat}|{r['deadline_misses']}|{r['simulated_queue_overflow_events']}|{r['dropped_blocks']}/{r['protocol_errors']}/{r['crashes']}|")
    lines+=['','长测设置总时限、2GiB自有进程树RSS、1GiB剩余主机内存和2秒虚拟积压中止阈值。普通开发/新环境安装可能在后台进行，真实主机CPU随CSV保存；不得称为隔离实验。最后的受控负载场景另加两个约50%占空的计算进程。完整状态以suite-status为准，未完成项不填0或提前列作通过。','','以下保留单目标历史基线；其Java版本、录音范围和实验阶段与以上不同。']
    update('BENCHMARK.md','\n'.join(lines))
    report=json.loads((ROOT/'research/traffic-matrix-analysis.json').read_text());corpus=json.loads((ROOT/'research/corpus-analysis.json').read_text())
    text=f'''## 三类警告音扩展结果（2026-11-28）

已登记49段实录/48来源组；726条件矩阵使用18个实录组，另有程序合成探针。726次执行对应{report['unique_input_target_strategy_conditions']}个输入/目标/策略组合和{report['distinct_input_sample_hashes']}个输入样本哈希，不能冒充独立实录数。六个推理文件SHA前后一致，冻结版本保存在705bc054；具体原始数据与配对分析见[扩展结果](docs/EXPANDED_RESULTS.md)。

432个SNR条件中，警笛录音轨SI-SDRi在-10/0/20dB分别为8.537/5.349/-12.630dB；喇叭对应-7.350/-9.067/-21.687dB。原参考包含原始背景，不是纯净警告声。部分喇叭明显过度衰减，不能因类别受支持就声称可靠提取。36对同输入独立策略比联合的录音轨SI-SDRi平均高4.989dB，但实时开销增加。

49源前最多5秒基线完成，复用8个既有成功记录，其他源在显式输入/重采样增益保护后继续；原失败状态和驱动保留，未重跑完成源。清单未标警告声的{corpus['source_catalogue_unlabelled_warning_count']}段不是人工确认负样本；其中铃最高原始分数0.1922，不据此编造误报率。详见corpus-baseline.csv和corpus-other-source-diagnostics图。

YAMNet只分类，所有铃声分离指标不适用；没有可靠人工标签，Precision/Recall/F1/FPR/FNR仍未验证。模板、阈值选择/留出分组工具和数学回归已经建立，未把测试夹具当真实实验。短事件输出总能量越限只叫响应代理。兼容/模拟混响/多普勒/幅度衰减也不等于实体麦克风或真实距离实验。

新增21配置与选择性模块长测见[BENCHMARK](BENCHMARK.md)。旧有效60分钟单目标结果继续保留，不能代替新增模块或ThinkPad实测。当前声学端到端、实际耳机/麦克风、盲听均待本人室内验证。以下为历史单目标实验的完整原始结论。
'''
    update('RESULTS.md',text)
    print('Updated current sections without deleting historical measurements')
if __name__=='__main__':main()
