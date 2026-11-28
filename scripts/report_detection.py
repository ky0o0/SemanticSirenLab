"""Publish only known-source detector numbers and measured diagrams; never user file logs."""
from pathlib import Path
import csv,hashlib,json,shutil
ROOT=Path(__file__).resolve().parents[1]
def main():
    snapshot=ROOT/'research/source-snapshots/v05-detection-stage1'
    if (snapshot/'manifest.json').exists():
        frozen=json.loads((snapshot/'manifest.json').read_text(encoding='utf-8'))
        for name,digest in frozen['files'].items():
            if hashlib.sha256((snapshot/name).read_bytes()).hexdigest()!=digest:raise RuntimeError('Published stage1 snapshot changed')
        print('Published v0.5 stage1 report/snapshot retained; use the v0.5.1 report for newer results')
        return
    batch=ROOT/'experiments/detection-v05-snr';summary=json.loads((batch/'summary.json').read_text());sources=json.loads((batch/'sources.json').read_text())
    for source in sources:
        if hashlib.sha256((ROOT/source['file']).read_bytes()).hexdigest()!=source['sha256']:raise ValueError('Public source changed')
    export=ROOT/'research/data/detection-v05-snr';export.mkdir(parents=True,exist_ok=True)
    for name in ('summary.json','cases.csv','windows.csv','sources.json'):shutil.copyfile(batch/name,export/name)
    stability=[]
    for folder in sorted((ROOT/'experiments').glob('detection-stability-*')):
        if not (folder/'summary.json').exists():continue
        policy=json.loads((folder/'research-policy.json').read_text());result=json.loads((folder/'summary.json').read_text())
        if not policy.get('public_export_allowed'):continue
        out=ROOT/'research/data'/folder.name;out.mkdir(parents=True,exist_ok=True)
        for name in ('summary.json','windows.csv'):shutil.copyfile(folder/name,out/name)
        stability.append(result)
    from export_research import clean
    old=ROOT/'experiments/extraction-long-v04/suite-status.json'
    if old.exists():
        out=ROOT/'research/data/extraction-long-v04/suite-status.json';out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(clean(json.loads(old.read_text(encoding='utf-8'))),indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    import matplotlib;matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    cases=list(csv.DictReader((batch/'cases.csv').open(encoding='utf-8-sig')));windows=list(csv.DictReader((batch/'windows.csv').open(encoding='utf-8-sig')))
    figures=ROOT/'research/figures';figures.mkdir(exist_ok=True)
    fig,axes=plt.subplots(1,3,figsize=(13,3.8),layout='constrained')
    names={'japan_kyoto':'Japan Kyoto siren','esc_siren':'ESC siren','car_horn1':'ESC car horn'}
    for ax,(key,label)in zip(axes,names.items()):
        for background in ('rain','crowd'):
            rows=[r for r in cases if r['target_source']==key and r['background_source']==background];ax.plot([float(r['source_snr_db'])for r in rows],[float(r['target_score_max'])for r in rows],'o-',label=background)
        ax.axhline(.35,color='gray',ls='--',label='initial threshold 0.35');ax.set(title=label,xlabel='Whole-source recording SNR (dB)',ylabel='Maximum raw target score',ylim=(0,1.02));ax.grid(alpha=.2);ax.legend(fontsize=8)
    fig.suptitle('36 artificial mixtures from 5 recordings · scores, NOT detection accuracy');fig.savefig(figures/'detection-v05-snr.png',dpi=180);plt.close(fig)
    fig,ax=plt.subplots(figsize=(7,3.6),layout='constrained');ax.hist([float(r['model_ms'])for r in windows],bins=24);ax.set(title='Official YAMNet CPU · 453 unpaced windows',xlabel='Model forward time (ms)',ylabel='Windows');ax.grid(alpha=.2);fig.savefig(figures/'detection-v05-model-latency.png',dpi=180);plt.close(fig)
    session=json.loads((ROOT/'research/detection-v05-session-test.json').read_text());fig,ax=plt.subplots(figsize=(6,3.4),layout='constrained');ys=session['restore_samples_relative_to_baseline'];ax.plot([.2*(i+1)for i in range(len(ys))],ys,'o-');ax.set(title='Measured inactive Windows session restoration',xlabel='Approximate seconds after restore request',ylabel='Session volume / original baseline',ylim=(.45,1.05));ax.grid(alpha=.2);fig.savefig(figures/'detection-v05-session-restore.png',dpi=180);plt.close(fig)
    header='''# v0.5 检测与提示阶段真实结果

测试日期2026-11-28，当前台式机AMD Ryzen 5 5600X（6核12线程），Windows、CPU YAMNet，TF线程1/1；不是ThinkPad测试。没有打开实体麦克风或声音设备。官方资产8项与49项锁定依赖已校验。

## 功能和故障修复

- 22项检测自测通过：真实官方模型与文件、状态机、去抖/保持/冷却、50% PCM、静音、回声上下文清空和工作进程释放。58项Python回归全部通过（包含旧提取成果保护与3个新增音频边界测试）。Java编译--release17；实际运行使用项目JDK25，目标机Java17运行仍须复验。
- 实际GUI操作完成文件导入、合成音乐PCM处理、开始/停止、警告、提示事件、Music factor/PCM applied=0.500，结束/Stop后1.000，三语/主题和正常关闭。所有提示played=0。截图是实际窗口，含公开测试文件名；最后日志字体/状态显示微调在截图之后，不能把截图误称为实体声音验证。
- Windows真实闲置RtkUWP会话完成7项检查：50%探测、基线降音、重复不叠乘、实际平滑恢复、心跳失联恢复、正常退出与15秒无输入退出。只验证一个闲置会话；Spotify/浏览器实际播放未验证。
- 初版Console.In.ReadLineAsync在.NET Framework会内联阻塞：18秒等待仍未退出（失败保留于开发记录）。改用独立读取任务后约15.53秒退出；正式回归为15.00秒。平滑恢复实测比例约0.602、0.692、0.800、0.922、1.000、1.000。它们是实际COM读回值，不是绘制的理想包络。
- 修复取消提示后回声屏蔽未解除、旧检测回调干扰新会话、会话请求队列无界、恢复日志非原子写和重复App控制冲突；输出错误现在有专门状态行。

## 离线分数与SNR探索

5个来源录音、41条件、36人工混合、453窗口。平均模型8.111ms，P50 8.044ms，P95 8.870ms，P99 9.431ms，最大9.865ms；无超过480ms的模型窗口。此为不按实时等待的CPU批处理，不能当作实际告警延迟或与旧Semantic Hearing的7.22ms作优化对照。

京都源前8秒原音15窗口中10个Siren分数≥0.35；加雨声−10至10dB各15窗口均未超过0.35，20dB只有2窗口超过。汽车喇叭原音9窗口只有1窗口Horn分数≥0.35：短事件加2窗口确认有遗漏风险。**以上是分数计数，不是检出率、误报率或漏报率**；标签没有独立事件核验。阈值0.35不因这些测试结果重新挑选。

原始CSV见research/data/detection-v05-snr；方法、来源SNR的局限与将来标签/率指标协议见docs/DETECTION_EVALUATION_V05.md。保留所有条件，不只成功案例。

![实际SNR分数](../research/figures/detection-v05-snr.png)

## 按实时时钟持续推理

循环同一5秒ESC录音，不增加独立来源数；启动/预热另计，不含在RTF中。CPU单核100%为基准，RSS是Python进程。软件窗口包含排队、预处理、模型、IPC，不含975ms上下文等待和输出设备延迟。

|输入时长|完成/提交|跳过|模型均值 / P99 / 最大(ms)|软件窗口均值(ms)|模型RTF|CPU均值 / 峰值(单核%)|RSS首→末(MiB)|
|---|---|---|---|---|---|---|---|
'''
    for s in sorted(stability,key=lambda x:x['duration_seconds']):
        m=s['model_ms'];header+=f"|{s['duration_seconds']}s|{s['completed']}/{s['offered']}|{s['skipped']}|{m['mean']:.3f} / {m['p99']:.3f} / {m['max']:.3f}|{s['software_window_ms']['mean']:.3f}|{s['model_rtf']:.5f}|{s['cpu_mean_one_core_pct']:.3f} / {s['cpu_peak_one_core_pct']:.1f}|{s['rss_first']/1048576:.3f}→{s['rss_last']/1048576:.3f}|\n"
    header+='''
两个完成测试均零模型超预算、零跳过、结果行数等于完成窗口数，无程序崩溃。1分钟加载预热约17.00秒，5分钟约16.71秒。输入累计帧数分别为2646000、13230000。没有测得真实声学端到端延迟。

历史键maximum_input_schedule_lag_ms只记录睡眠前处理超期，未测Windows唤醒抖动；其零值不代表真实调度零抖动。更长测试、实机时钟抖动和完整应用长稳仍待后续执行。短期RSS稳定不能证明永久无泄漏。

![模型前向时间](../research/figures/detection-v05-model-latency.png)

![实际会话恢复](../research/figures/detection-v05-session-restore.png)

当前没有“优化后更准/更快”的科学结论：新模式与旧提取模型不同，453窗口和10窗口自测也不是相同工作负载的前后配对。可确认的前后修复是控制器失联计时器从失败变为通过。

## 待本人或后续验证

真实麦克风、XM6/3.5mm/蓝牙提示、回声盲区、听觉与声压、Spotify/浏览器实播、设备更换/拔插/睡眠、ThinkPad X14，以及经核验标签的检出/误报/漏报和声学响应，均未完成。旧提取长测已按本人切换方向取消，完成/部分原始数据保留，未把中断条件标通过。
'''
    (ROOT/'docs/DETECTION_RESULTS_V05.md').write_text(header,encoding='utf-8')
    snapshot=ROOT/'research/source-snapshots/v05-detection-stage1';snapshot.mkdir(exist_ok=True)
    files=['backend/detection_worker.py','backend/yamnet_backend.py','backend/detect_prepare.py','java/src/lab/WarningBackend.java','java/src/lab/WarningState.java','java/src/lab/WarningAudio.java','java/src/lab/DetectionStability.java','native/AudioSessions.cs','scripts/benchmark_detection.py']
    hashes={}
    for name in files:
        target=snapshot/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/name,target);hashes[name]=hashlib.sha256(target.read_bytes()).hexdigest()
    (snapshot/'manifest.json').write_text(json.dumps(dict(scope='Detection source snapshot. UI-only final changes do not alter measured worker/state algorithms.',files=hashes),indent=2)+'\n',encoding='utf-8')
    print('Exported only known-source new detector measurements:',len(stability),'streams, 41 conditions; wrote 3 figures')
if __name__=='__main__':main()
