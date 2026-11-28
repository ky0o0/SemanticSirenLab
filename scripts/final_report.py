"""从保存的实测生成中文交付报告，不把尚在运行的测试写成通过。"""
import json
from datetime import datetime
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def f(value,digits=3):return '未测' if value is None else f'{value:.{digits}f}'

def main():
    out=ROOT/"research/historical-report-v02";out.mkdir(parents=True,exist_ok=True)
    checks=sorted((ROOT/'research/verification').glob('*/results.json'))
    verification=read(checks[-1]) if checks else {}
    lines=['# SemanticSirenLab 最终交付报告','',f'生成时间：{datetime.now():%Y-%m-%d %H:%M:%S}（本机日本时间）。',
        '','## 交付与运行','',
        '- 已在原项目继续开发，保留原代码、原实验与本地Git历史。Java17、官方39.pt、Python/PyTorch CPU；未训练、修改权重或改换模型。',
        '- 本机App：本目录Start.cmd；已编译build/SemanticSirenLab.jar。源代码在java、backend、scripts；默认输出关闭。',
        '- 迁移包：上一级SemanticSirenLab-migration.zip；同内容源码副本SemanticSirenLab-source.zip；脱敏研究数据包SemanticSirenLab-research-data.zip。校验见上一级DELIVERY_SHA256.json。',
        '- Setup/Check/Start/Test/Benchmark一键入口齐备。新机重建venv，校验官方源码与39.pt；不复制本机Python环境，无RTX依赖，不改FRC或系统安全配置。',
        '- 私有仓库：https://github.com/ky0o0/SemanticSirenLab 。已本人登录并成功推送；最终远程SHA与核对时间在本地BACKUP_STATUS.json。原本地main历史保留，远端是逐阶段线性脱敏快照，未强推。','',
        '## 完成的开发与修复','',
        'Live提供设备枚举、Start/Stop、AI开关、默认静音、音量限制、真实波形/电平、推理/IPC/资源与错误状态。Test提供本地音频导入、官方推理、波形/频谱对比、显式低音量试听、性能测试、保存WAV/CSV。Results读取真实历史、筛选、数值排序、图表和CSV；源码包可回退到research/data。','',
        '修复模型加载中Stop的竞态、子进程清理、文件尾部lookahead遗漏、共享输出缓冲快照寿命、左右声道增益差、AI OFF资源采样误记0、系统CPU查询阻塞处理线程、迁移后历史结果丢失，以及播放中音量不更新。所有Test后台任务先停试听；无效或写入中JSON有提示，超限实验不会显示为稳定通过。','',
        '数据传输使用带帧数/采样率握手及请求序号的SH02二进制管道；输入/输出缓冲复用，波形快照10Hz，CSV有界异步写入。模型只在每个后端启动时加载一次，三个原始流式状态跨块传递，AI切换/新会话才重置。','',
        '## 性能优化和长时实测','',
        '原始416帧块只有9.433ms音频预算；默认832帧为18.866ms，另有32帧前看。合并块降低RTF但增加算法等待，不能把模型耗时当声学端到端延迟。','',
        '| 对照 | 实测 | 解释 |','|---|---|---|',
        '| 原始日本录音基线 | 416帧，均值7.225ms，P95 8.434ms，最大28.045ms | 存在超预算；不是当前App长时成绩 |',
        '| 400块配置矩阵 | 旧复制416帧RTF 0.780；复用832帧RTF 0.437 | 模型输出数值对齐小于1e-4，网络/权重不变；顺序测试负载不完全相同 |',
        '| 一分钟等待策略 | 原策略CPU约138%、P99 9.708ms；低空转CPU约61%、P99 10.795ms | 2线程832帧；16块真实协议输出逐值相同。CPU单核=100%，尾延迟略增 |','',
        '| 版本/时长 | 块数 | 均值/P99/最大 ms | 超预算块 | 模拟队列超限 | 丢请求/崩溃 |','|---|---:|---|---:|---:|---|']
    pending=[]
    for suite in ('stability-v2','stability-passive-v3'):
        path=ROOT/'experiments'/suite/'suite-status.json'
        if not path.exists():continue
        for run in read(path)['runs']:
            s=run.get('summary')
            if not s:pending.append(f"{suite}/{run['minutes']}分钟：{run['status']}");continue
            lines.append(f"|{suite}/{run['minutes']}分钟|{s['completed_blocks']}|{f(s['mean_ms'])}/{f(s['p99_ms'])}/{f(s['max_ms'])}|{s['deadline_misses']}|{s['simulated_queue_overflow_events']}|{s['dropped_blocks']}/{s['crashes']}|")
    if pending:lines+=['','未完成测试：']+['- '+x for x in pending]
    lines+=['','旧一小时729次模拟队列超限，明确不满足实时容量标准。新旧轮主机负载不同，不能把差异全归因于单个参数；即使队列不超限，也不代表硬实时或物理声卡无xrun。各轮P50/P95/RTF、CPU均值/峰值、RSS变化和每分钟曲线见BENCHMARK、research/tail-analysis。','',
        '逐块复核旧一小时：2258个超预算块中2023个模型step本身已超预算，超预算块约98.7%的IPC时间在模型step边界；全程IPC减模型均值约0.204ms。step也包含调度等待，不能据此断定全部是算子计算，更不能确定某个外部进程为原因。','',
        '## 数据集与准确性实验','',
        '- 14段真实、可追溯许可录音，包含三段日本警笛现场、其他警笛、喇叭、铃、发动机、人群、风、雨和城市背景。元数据含来源/许可/采样率/声道/时长/哈希；录音不上传。',
        '- 120组已知独立录音轨人工混合：4目标轨×5背景×六级SNR（-10/-5/0/5/10/20dB）。平均录音轨SI-SDRi分别约+5.318/+4.938/+3.112/-0.347/-4.380/-13.419dB。目标轨带原现场背景，不能叫纯净警笛分离准确率；高SNR下降需听评区分背景去除与目标失真。',
        '- 9段来源标注负样本：输出/输入RMS约-37.5到-10.5dB；没有人工核验前不转换成误报率。提供人工标注评估脚本，未知标签排除并保留分母。',
        '- 15个采样率/声道案例：16/22.05/44.1/48/96kHz统一正确重采样；普通立体声、单声道平均复制、单侧复制。比较的是数值敏感性、耗时和资源，不把复制声道写成真实双耳录音。',
        '- 研究SVG/PNG和CSV已生成；本地experiments保存原始完整数据，research保存路径脱敏副本。没有干净参考的实录不报告纯净SI-SDR或虚构分类置信度。','',
        '## 自动测试、审计与复现','',
        f"最新完整回归：{checks[-1].relative_to(ROOT).as_posix() if checks else '尚无'}；退出码{verification.get('exit_code','未测')}；Python测试计数{verification.get('python_unit_tests',[])}；Java class major {verification.get('java_class_major','未测')}。原始日志留本地，发布日志已脱敏。",
        '模型原forward与状态、批大小/复制优化、不同采样率与声道、NaN拒绝、无警笛数据元信息、协议、启动取消、错误路径、正常关闭和布局都有自动检查。数据集音频不在迁移包时，媒体哈希测试明确跳过；不冒充已验证。',
        '新目录环境重建安装已通过；另外对不带录音的源码包进行模型/协议/历史结果/布局/退出测试，运行依赖在该次检查中复用本机已安装资产，不能称为第二台电脑验证。审计结论、证据和边界见AUDIT.md。','',
        '## 文档与尚需本人完成的事项','',
        'README、ARCHITECTURE、RESULTS、BENCHMARK、DATASET、RESEARCH、MIGRATION、CHANGELOG、TODO、AUDIT及GitHub备份说明齐备。RESEARCH按论文页码/章节和官方源码位置说明原理、硬件、模型、论文指标/结果、局限及本项目差异，不夸大创新性。','',
        '当前无可枚举的麦克风，ThinkPad和XM6实际链路未验证。待目标机到货后，先静音检查麦克风，再由本人室内低音量验证有线输出/ANC、立即停止、拔插、音乐共享、长时声卡连续性和真实声学端到端延迟。需要人工标注、独立纯净目标参考、盲听和真正耳位双耳对照后，才能进一步评价检出、误报及空间线索。','',
        '当前GitHub授权已完成，无待处理付费或系统权限事项。若新机缺JDK或需要GitHub备份，分别由本人安装JDK/完成新机设备登录；启动App本身不要求GitHub。无人值守期间未开启麦克风录音、播放声音、上传环境录音、改系统安全设置或自动重启/关机。原型仅限室内受控研究，不作为道路交通安全保障。','']
    (out/'FINAL_REPORT.md').write_text('\n'.join(lines),encoding='utf-8')
    print('Generated FINAL_REPORT.md from saved measurements; pending runs:',len(pending))
if __name__=='__main__':
    import sys
    if '--legacy' in sys.argv:main()
    else:print('Legacy v0.2 generator: no current documents changed. Use expanded_docs.py and current FINAL_REPORT.md. Explicit --legacy writes only research/historical-report-v02.')
