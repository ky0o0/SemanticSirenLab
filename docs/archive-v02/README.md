# Semantic Siren Lab

> 2026-11-28深度开发进行中：已扩充49段录音并完成726条件矩阵，正在接入多目标UI与Experiment模式。当前新功能/剩余工作见[DEVELOPMENT_STATUS.md](DEVELOPMENT_STATUS.md)、[TASK_QUEUE.md](TASK_QUEUE.md)。下面及旧FINAL_REPORT保留上一轮交付基线，不能作为本轮所有新增功能已经验收的声明。

Windows11室内研究原型：Java17桌面 + 本地Python/PyTorch CPU + Semantic Hearing官方39.pt。网络和权重不修改，不训练AI。**尚未证明可靠检出日本救护车；不用于道路安全保障。**

## 启动与三页功能

本机直接双击 **Start.cmd**；声音输出默认关闭。所有无人值守实验均使用录音文件、保持静音，不开启麦克风或试听。

- **Live**：麦克风/输出设备、Start/Stop、AI开关、限量音量、实时双波形、电平、模型/IPC/软件队列时间、CPU/RSS、异常提示。没有麦克风时可选“录音文件模拟”。AI OFF会静音，不控制耳机ANC。
- **Test**：导入WAV/MP3/FLAC/OGG，运行真实官方AI，比较实际波形与Welch频谱，查看P50/P95/P99/RTF，保存输出WAV与逐块CSV，运行静音性能测试和声学录音候选延迟分析。试听按钮只有本人明确点击才打开低音量输出；本轮未进行物理播放验收。
- **Results**：从保存的JSON读取历史实验，按条件筛选、数值排序、画图、导出CSV。未测量值为空，不生成模拟演示数据。

顶部“立即停止所有音频输出”始终可用。默认增益10%，最大25%，另有0.15数字峰值限制；这不能保证不同设备/系统音量下的实际声压。真实耳机验证必须在室内低音量完成。

## 当前证据与重要限制

14段许可明确的公开录音；120组标注的人工混合、9段负样本、15种通道/采样率测试已经执行。1、5、15、30、60分钟有状态Java/Python通信测试均运行完成，但旧60分钟发生729次虚拟队列超限，**不满足实时容量标准**。低空转60分钟复测190,818块全部完成，队列超限/丢请求/崩溃均0；IPC均值8.644ms、P99 10.996ms，仍有88个单块超预算。主机负载不同，不能把跨轮差异全归因于优化；实际声卡未验收。完整数字见 [RESULTS.md](RESULTS.md)、[BENCHMARK.md](BENCHMARK.md)。

Python自动测试、Java协议/限幅/异常/取消/生命周期、正常UI启动关闭、不同目录新建venv安装均已实际执行；原始日志保留本地，脱敏验证结果在research/verification。没有打开真实麦克风、播放声音或修改FRC/系统安全配置。

当前桌面无可用采集设备；ThinkPad X14、内置麦克风、3.5mm XM6/ANC、拔插、音乐共享及真实声学端到端延迟仍待硬件验证。普通立体声和复制声道都不是真实耳位双耳。模型是声音提取器，不返回救护车分类置信度。

## 一键入口与迁移

| 入口 | 用途 |
|---|---|
| Setup.cmd | 项目内Python环境、固定CPU依赖、官方源码/权重下载校验、Java17目标编译 |
| Check.cmd | 环境、模型完整性、输入输出设备枚举；不打开音频设备 |
| Start.cmd | 启动桌面App |
| Test.cmd | 基础模型、流式/多块/采样率、协议、异常、启动关闭测试；不播放 |
| Benchmark.cmd | 1分钟录音文件静音性能测试；-Long -Include60运行1/5/15/30/60分钟 |
| Research.cmd | 按需取得许可录音，重做120混合/9负样本/15兼容案例；-Tune再加CPU配置矩阵，静音且每次新目录 |

迁移包不含无法跨机器使用的venv，也不含模型、凭据或音频。新电脑解压后先Setup，再Check、Test、Start；需要已有JDK17或更新JDK，不需要RTX/CUDA，也不强制安装Git。JDK路径不在标准位置时，可仅在当前PowerShell设置 `$env:LAB_JAVA_HOME='JDK目录'`。完整说明见 [MIGRATION.md](MIGRATION.md)。

公开样本按需取得：`scripts/dataset.ps1`。没有下载音频时，数据集媒体哈希测试会明确跳过；基础官方模型和数字输入回归仍可执行。所有下载来源/作者/许可见 [DATASET.md](DATASET.md)。

## 架构、性能与研究资料

默认832帧/44.1kHz（18.866ms音频），内部原生decoder仍13×32=416帧，另有32帧前看。2线程、子进程KMP_BLOCKTIME=0降低空转；不改全局环境。模型推理时间、IPC往返、软件队列和真实声学端到端延迟分别记录；后者未测时为null。

- [ARCHITECTURE.md](ARCHITECTURE.md)：数据流、状态、线程、安全输出与生命周期。
- [BENCHMARK.md](BENCHMARK.md)：真实预算、分位数、RTF、资源、超时与长时限制。
- [RESULTS.md](RESULTS.md)：混合/负样本/兼容性结果；没有纯净警笛参考时不伪造质量真值。
- [RESEARCH.md](RESEARCH.md)：原论文页码/章节、官方硬件和结果，与本项目的区别。
- [RESEARCH_PLAN.md](RESEARCH_PLAN.md)：目标机、独立参考、盲听、空间线索与真实声学延迟的后续室内方案。
- [CHANGELOG.md](CHANGELOG.md)、[TODO.md](TODO.md)、[docs/PROGRESS.md](docs/PROGRESS.md)：修复、未验证事项和恢复开发记录。
- research/figures：发表用SVG/PNG；research/tables与research/data：真实汇总和路径脱敏CSV/JSON。

原始音频、逐块数据和旧版本基线在本地experiments；Git私有备份只上传非敏感数值副本，不上传声音、模型或私人路径日志。公开录音也不自动上传。

## GitHub与版本管理

唯一授权私有仓库：[ky0o0/SemanticSirenLab](https://github.com/ky0o0/SemanticSirenLab)。每个重要阶段验证、提交并以普通fast-forward推送。原本地main历史完整保留；为避免旧历史中的音频进入远端，远端使用独立线性快照，详见 [GITHUB_BACKUP.md](GITHUB_BACKUP.md)。最新核对状态在本地BACKUP_STATUS.json，不含凭据。

## 目录

```text
java/src/lab/        Java17界面、Java Sound、IPC、日志、测试
backend/            原网络加载、worker、文件实验、指标/延迟分析
scripts/            环境、构建、测试、性能、数据、图表和私有备份
vendor/manifest.json 固定官方版本、URL和SHA256
samples/            本地公开音频与来源清单；媒体排除于Git
experiments/        本地原始输入/输出和逐块实测
research/           脱敏发布数据、图表、验证记录
.runtime/ .venv/    本机运行时/缓存/加密凭据，全部排除于Git和源码包
build/              --release17构建产物
```

Semantic Hearing网络、训练方法、39.pt和20类定义属于原作者。本项目新增桌面与研究基础设施，不夸大算法原创性。上游完整署名和许可见THIRD_PARTY_NOTICES.md、docs/TECHNICAL_SOURCES.md。
