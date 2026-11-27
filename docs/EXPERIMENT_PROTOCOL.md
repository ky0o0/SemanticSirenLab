# 实验方法与延迟定义

## 当前完整研究入口（2026-11-28）

默认832帧、18.866ms预算，32帧前看；与下文第一轮416帧/旧复制计时区分。当前模型step输出使用共享视图而非每次额外复制。完整最新统计见根目录BENCHMARK.md。

`Test.cmd`跑基础回归；本地有警笛/雨声WAV时，追加两个真实文件流默认静音测试，否则明确跳过。`Benchmark.cmd -Long -Include60`顺序完成五个时长。`Research.cmd`重做120混合/9负样本/15通道采样率案例，`Research.cmd -Tune`再加400块CPU矩阵；按时间建立新目录，缺少许可录音时按清单下载，不打开声卡。Study和Tuning直接调用时须选择新的--output/--out目录，已有非空结果目录会拒绝覆盖。

长时测试逐块连续性、每分钟P99/主机负载/RSS及最慢块可运行`scripts/analyze_tail.py`重算；相关性仅为描述性证据，不作具体进程的因果归因。当前展示的基线图表脚本读取固定已完成实验目录；不会将新实验自动替换为旧基线。

## 第一轮保留的可重现命令

在项目根目录 PowerShell 执行（全部不播放声音）：

```powershell
.\.venv\Scripts\python.exe backend\validate.py samples\japanese-ambulance-preview.mp3 --threads 2 --output experiments\japan-repeat-t2
.\.venv\Scripts\python.exe backend\validate.py samples\esc50-rain.wav --threads 2 --output experiments\rain-repeat-t2
.\.venv\Scripts\python.exe backend\mixture_experiment.py
.\.venv\Scripts\python.exe backend\soak.py --seconds 120 --threads 2
.\scripts\test.ps1
.\scripts\start.ps1 --file-test experiments\japan-baseline-t2\original_channels\input.wav
```

为每次正式比较使用新的输出目录；部分固定名称的实验脚本重新执行会更新同名结果，正式研究请先复制归档。保留Windows电源模式、后台应用、温度、线程数、设备格式、增益、ANC状态、录音来源和哈希。此轮数据是单次测量，不是严控后台负载的统计对照；小幅运行时间差不能视为显著改进。

离线验证保存原输入、提取输出、逐块CSV和JSON；普通录音不是纯净目标真值，不计算日本录音的SI-SDR、检出率或误报率。已知加法混合实验另保存reference_recording与added_background；其SI-SDR参考**整条警笛现场录音**，其中含原背景，指标不是纯净日本警笛质量，也不证明泛化能力。

## 四种时间必须分开

| 字段 | 测量边界 | 不包含/局限 |
|---|---|---|
| model_predict_ms / model_ms | Python `Extractor.step` 的计时；包含输入张量整理、原predict与输出拷贝，eval/no-grad，模型已预加载 | 不含Java IPC、设备缓冲、声音传播；不是纯神经算子Profiler时间 |
| ipc_roundtrip_ms | Java开始组装/发送窗口，到收到处理音频 | 已含模型耗时，不能再与模型时间相加 |
| after_read_to_enqueue_ms | 一块输入读取完成，到处理后音频写入输出队列（静音时无设备写入） | 不包括整块采集时间、读取前设备等待、DAC/ADC、耳机及传播 |
| input_queue_ms / output_queue_ms | Java Sound `available` 与队列容量推算的已报告缓冲帧数 | 是软件可见估计；驱动、硬件、Windows混音缓冲可能不完全可见 |
| acoustic_e2e_ms | 真实源声学事件到耳机实际声学输出之间的同步测量 | 当前为空/未测量；绝不用上面时间相加冒充实测 |

应用窗口416帧=9.433ms、lookahead32帧=0.726ms，应在讨论算法缓冲时单列。请求计时不满足9.433ms预算时累加deadline_misses；不一定已发生听得到的卡顿。output_empty_events为运行中观察到播放队列空的次数，是卡顿候选，非硬件xrun计数。超过50ms采集积压停止会话；后端请求超过约2秒销毁子进程并关闭输出。

CSV的backend_cpu_one_core_pct以一个逻辑核占满=100%，可能超过100%；Python RSS为进程驻留内存。界面Java CPU按全机归一化，Java内存显示堆占用，不能与Python RSS直接当作统一的总RSS。

## 实际声学端到端分析工具

界面“分析端到端录音”或 `backend/latency.py recording.wav` 接收同一录音时钟的双通道同步WAV：左声道是目标参考，右声道是真正耳机声学输出。必须确认没有直达漏音、通道串音或把软件数字输出冒充声学输出；注明麦克风位置、传播距离和驱动设置。若现有设备无法取得可靠同步参考，就保留为待测；应用运行不需要购买其他硬件，本轮也不采购或假定额外设备。

工具给出互相关候选延迟与相关度、竞争峰比例；周期性警笛可能相差一个周期而仍高相关，必须人工看波形/多次事件核对。即使候选清晰，工具也不会自动把acoustic_e2e_verified设为true。50ms合成移位单元测试仅验证分析算法，**不是声学实测**。如果被测模型改变波形很多，互相关也可能失败。

## 检出与误报研究

本模型是条件声音提取器，不返回“日本救护车存在概率”。不能把输出RMS、非零输出或一般警笛类别当作已经检出的日本救护车。

准备多个独立日本警笛实录，以及汽车、音乐、人声、雨、其他警报等无目标对照；划分调参集与最终测试集。人工标记输入是否存在目标、盲听输出是否仍可辨认目标，记录听评者、背景、距离/信噪条件、时间区间和不确定项。勿在道路交通中进行佩戴测试。

复制 `experiments/annotations-template.csv`，仅填真实标注：target_present及target_audible_in_output为0/1，不确定留空。执行 `backend/evaluate_annotations.py annotations.csv` 得到TP/FN/FP/TN、检出率TP/(TP+FN)、误报率FP/(FP+TN)；无分母返回null，不把未标注当负样本。报告每个分母和人工判定方法；这不是新增训练或自动分类网络。

## ThinkPad硬件测试顺序

先关闭播放完成采集与波形测试；确认没有旁人谈话且不保存录音。接3.5mm耳机、确认耳机本身ANC状态，再把音量设到最低并显式开启软件输出。检查Stop和立即静音、AI切换、拔插设备、多应用音乐共享播放、连续性与电平。再做长时间、背景噪声和声学延迟实验。未经本人控制的输出设备或有声学反馈风险的摆位，不进行有声测试。
