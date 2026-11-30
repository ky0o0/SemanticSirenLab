## D111b门控一致性

DetectionEngine以gateLock协调提示开始／结束与每次PCM读取后的enabled／offer。局部blocked仅控制状态提示，不能再作为后端是否启用的唯一依据。持有锁的范围不包含设备read或子进程推理。测试专用JavaSound SPI仅临时classpath，不进入生产JAR。详docs/CAPTURE_RECOVERY_D111_ZH.md。

> D112：DetectionWindow持有DetectorService，后台创建WarningRuntime／Python模型；每轮WarningBackend只租用模型、拥有独立窗口／队列／计数。Stop结束会话而不结束模型，关闭App才释放；Live／Test／Simulation共用。没有模型就绪不打开mic。异常与启动器子进程清理见docs/MODEL_STARTUP_D112_ZH.md。

# v0.7.2增量

D96在模拟后台线程比较准备WAV／cue／设置／实际模型与计算类／DSP／依赖身份及15文件SHA，历史与导入未完成时禁操作，不在EDT做哈希；完全一致才能复用并明确无新AI。D97序列化会话桥有握手／排队预算、协议上限、终止心跳后的恢复宽限和JVM退出钩子，原生会话恢复算法不变。详见docs/SAVED_RESULT_REUSE_D96_ZH.md、SESSION_BRIDGE_D97_ZH.md。

# v0.7 文件模拟数据流

降噪前环境 → 真实YAMNet → scores.csv → Java WarningState精确gain/cue → Python公开幅频近似／假设Pa／五个同帧WAV／声级CSV → Live共享帧轴双图与播放器。新输出帧数严格取环境长度。输出Mute与testMode解耦；启动许可不等于启动播放，mic仍手动确认。

> v0.6 操作体验更新：默认本地 alexgrohl 音乐、一键完整模拟、真实 AI 驱动 WAV 与三轨独立进度/导出；完整说明及验证范围见 [SIMULATION_V060](docs/SIMULATION_V060.md)。旧实验结论不变。

> v0.5.2：30min核心3748/3748、0跳过；输入块仍有2次>20ms迟到。实际Java17/参数保存与状态切换/静音GUI重启验证通过。官方移动资产732窗出现127窗0.35决策变化，未替换桌面模型、无准确率。最新证据见[docs/DETECTION_RESULTS_V052.md](docs/DETECTION_RESULTS_V052.md)。全部旧结果保留。

# v0.5检测数据流优先

文件/本人麦克风 → DetectionEngine → WarningBackend二进制管道 → 官方YAMNet CPU → 警笛/喇叭分数 → WarningState → 独立提示及WarningAudio音乐包络 / SessionVolume选中Windows会话。默认禁止输出；提示期间麦克风屏蔽并重建上下文。详见docs/DETECTION_CODE_GUIDE_ZH.md。以下旧提取架构保留，当前不继续优化。

> v0.4 当前范围：仅Siren/Car Horn，铃/YAMNet正常流程已退役。 四天任务进行中，最新范围/状态见[docs/ARCHITECTURE_V04.md](docs/ARCHITECTURE_V04.md)。下方旧v0.3成绩/说明保留为历史，不代表本轮已重测。

# 软件架构与数据流

## 2026-11-28多目标扩展

四个页面仍由Swing EDT负责交互；Live音频线程、独立铃分类线程、文件ProcessTask、结果SwingWorker和低频绘图各司其职。Live/Test/Experiment重任务在界面中互斥。普通文件任务有20分钟总看门狗，矩阵任务50分钟；取消/超时会清理自有进程树，超时与用户取消分开报告。

Semantic Hearing类向量使用官方零基car_horn=4/siren=16。联合策略一次multi-hot提取，只有联合波形；独立策略共享同一只读eval权重，持有独立标签/输入缓冲/官方状态，真实分量相加并传给显示。切换目标、策略或AI时重置历史并关闭声音，避免旧条件残留。声音播放限幅只作用于受控播放，不伪改保存的浮点研究输出。

SH02保持原命令1/2/3，并增加4（目标掩码）、5（返回独立分量）、6（联合/独立策略）；分量固定按官方索引顺序horn、siren传输，不能依赖UI勾选顺序。原始PCM和序号验证不变。

BellBackend另启动.venv-yamnet进程，原始44.1kHz快照平均成单声道，用975ms环形上下文、约480ms步进、容量1待处理队列异步分类。实际跳窗计数；AI关闭会清空上下文与旧分数。YAMNet为16kHz/521类原始sigmoid分数，198铃/302喇叭/390警笛。文件分类在重采样超峰值时使用有记录的整段线性增益，不裁切波形。Live的YL02协议在YL01字段上增加实际窗口重采样增益；有效幅度不改变，超范围时整窗线性缩放，CSV/模块提示可查。启动60秒、请求5秒看门狗；不把分类输出当音频。长测冻结版使用YL01，原始代码/数据保留；发布版增加边界保护并单独回归。

配置实验由experiment_config.py生成真实文件/条件/数值；research-policy.json只有源路径和SHA都匹配公开许可清单时才允许导出。未知文件留在本地，Live会话默认不发布。research_batch.py逐例记录源码SHA/来源组/混合参数；恢复在新子目录继续，不覆盖原例。evaluate_labels.py只接受本人明确核验的标签进行阈值选择/留出评价，当前无可信分类率。

原创架构与工作原理SVG/PNG见research/figures/software-principle、system-architecture、official-model-flow；论文图未复制。以下原版管线细节继续适用，新增目标/分类按本节扩展。

此项目新增的是桌面音频管线、进程协议、实验基础设施和研究界面；网络、权重和声音类别来自Semantic Hearing作者。官方代码commit和文件SHA256保存在vendor/manifest.json。

## Live：真实输入到输出

```text
Java Sound TargetDataLine（用户选择的麦克风）
  → PCM16，优先44.1kHz；必要时由Java Sound转换48kHz
  → 单通道明确复制 / 普通双通道保留
  → 窗口：32帧历史 + 416/832/1664帧当前 + 32帧前看
  → 本地子进程stdin二进制SH02协议
  → Python，固定哈希39.pt，CPU，eval + inference_mode
  → 原版Net.predict与持续enc/dec/out状态
  → stdout返回序号、真实计时/资源采样、双通道float32
  → Java音量平滑 + 峰值限幅0.15
  → 显式开启后才打开Java Sound SourceDataLine
  → Windows输出设备 → 3.5mm耳机；耳机ANC独立
```

文件模拟模式只替换输入来源，仍经过同一官方模型与IPC，不播放提前处理的结果。真正麦克风/有线XM6线路尚待硬件验收。

## 模型与状态不变量

原采样率44100Hz、输入张量[1,2,T]、标签[1,20]，siren零基索引16。原配置L32，decoder chunk_size13，原生输出416帧，实际9.4331066ms。默认832帧合并两个原生块；**内部decoder仍为13，没有改变网络架构或权重**。外部块等待变为18.8662132ms，32帧前看为0.7256236ms；这些不是声学端到端实测。

每会话只加载一次模型，连续调用predict时保留全部三个状态；新会话、AI切换时清零。AST加载选择官方文件中的完整原类和函数，跳过训练/评估导入副作用。复制优化只复用输入张量和协议缓冲；未改变原版运算。回归测试对比原生416帧、832/1664帧、旧复制路径和原forward，并检查整个state_dict在推理前后不变。

## SH02本地管道协议

握手：ASCII `SH02`，随后大端int32输出帧数、大端int32采样率。请求命令1后跟大端int64序号、固定(帧数+64)×2个小端float32；返回同序号、大端double模型计时、CPU百分比、RSS字节，然后帧数×2个小端float32。命令2重置状态，命令3正常退出。

序号不匹配、非法尺寸、非有限音频、后端退出均报错，不能悄悄丢块。启动最多30秒；单请求约2秒超时后销毁自有子进程。停止标志也参与启动看门狗，关闭窗口可取消尚在加载的模型。无TCP端口，无云端推理。

## 线程、内存和生命周期

- Swing EDT只更新控件和绘图；文件导入、AI实验、结果读取、试听、CSV写盘各有受控后台任务。
- Live的音频窗口、PCM与输入/输出协议缓冲复用；界面最多10Hz复制一份波形快照，避免共享缓冲被下一块覆盖。
- CSV有界4096行队列，格式化/文件写入离开音频线程；日志失败或队列满明确终止，不静默丢实验数据。
- 麦克风缓冲约60ms，软件可见积压超过50ms停止；输出请求三块容量。实际驱动分配可能不同，必须按设备测试。
- 全机CPU查询可能阻塞数百毫秒，因此放到独立低频采样线程；PythonCPU/RSS每约0.5秒采样并缓存。CPU以单个逻辑核满载=100%，不是全机百分比。
- 恢复开发后增加子进程专用KMP_BLOCKTIME=0，让OpenMP线程在块间休眠，降低空转CPU。只作用于Python子进程，不修改全局/FRC环境；以真实数据披露少量计算延迟代价。可用JVM属性lab.kmpBlocktime显式对照，网络及权重不变。
- Stop/立即静音清空并关闭播放线路；AI OFF静音并关闭输出，恢复AI后仍需显式开启输出。关闭App清理自有任务树、流、线路、看门狗与计时器。
- Test试听也经过低增益和限幅；Live与Test重任务互斥，避免资源争用/声学反馈。输出硬件故障下的真实效果仍须实测。

## Test和Results

Test通过SoundFile解码实际文件，以有状态原网络逐块处理，写入浮点input/output WAV、逐块CSV、summary.json和analysis.json。频谱由实际前30秒样本Welch功率谱计算；波形为实际左声道min/max包络。导入新文件/新任务时清空旧结果，防止数据与文件名错配。原始音频与提取结果只有用户点击试听后播放。

Results后台扫描本项目experiments下的已保存summary/reference_metrics JSON；空缺指标保留为空，不补成0，不生成演示数据。可筛选、按数值排序、比较图表和导出当前表CSV。相同目录存在完整reference_metrics时不再重复列出summary。

## 数据与隐私

实时麦克风只在内存和子进程管道中流转，不长期保存、不上传；CSV包含性能数值和设备元数据。用户显式导入的离线文件会保存工作副本和AI结果。测试数据集是已声明许可的公开录音；人工混合在每个summary中标记。声学端到端字段默认null，合成移位单元测试不改变这一状态。
# v0.5.3 检测增量

默认Keras与实验性LiteRT使用同一Java YD01通信及官方YAMNet警笛390/喇叭302；LiteRT是相同原始HDF5图的本地全浮点编译，独立锁定环境，不是此前下载的量化移动候选。默认未切换，39.pt旧提取架构保留暂停。

文件输入 → 私有PCM副本 → 20ms块末时钟 → 42998帧上下文/21168帧hop → 有界待推理队列 → CPU模型 → 有界完成结果FIFO → 警告状态/静音PCM增益/实际UI。系统CPU遥测和GC通知离开输入时钟；缺窗重置连续证据，异常恢复音乐。

检测四页和离线记录数据流见[WORKSPACE_V053](docs/WORKSPACE_V053.md)。重放不调用模型，文件FFT不访问音频设备；不能将分类分数当作声音提取输出。最新块末时钟/四页集成仍需新的可见GUI验证，旧1306dcb核心构件及其源码独立冻结。


## v0.5.4安全与研究分支

```mermaid
flowchart LR
  F[许可音频文件] --> W[Java分窗与块末时钟]
  W --> P[Python官方模型 CPU]
  P --> S[实际390与302分数]
  S --> G[EDT代次与过期检查]
  G --> L[确认 冷却 保持状态机]
  L --> A[静音默认 PCM音乐与提示]
  L --> V[选定外部会话音量]
  E[输出工作线程故障] --> R[先解除输出与请求音乐恢复]
  R --> C[关闭检测与资源]
  C --> U[再更新界面终态]
  K[隔离研究的完整521缓存] --> J[同一Java状态机离线重放]
  J --> D[有范围说明的CSV 图表 文档]
```

正常模型类别和警告参数没有被研究候选静默替换。输出错误的安全动作先于Swing通知；分类器退出是另一种受控软件故障，保留错误及不完整文件状态。上述模型/软件时钟不包含物理耳机、空气传播或人的反应。
