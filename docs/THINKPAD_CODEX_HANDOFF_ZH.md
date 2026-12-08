# SemanticSirenLab：新 ThinkPad 与 Codex 完整交接

交接日期：2026-12-01（日本时间）。依据旧电脑实际源码、构件摘要、实验记录和安装脚本核对。本文是交接检查点，不表示已经在 ThinkPad 安装、迁移或验收成功。本文只新增文档，没有修改软件、安装或更新程序、下载资产、删除文件或启动声音设备。

## 1. 给新 Codex 的首要指令

**请先读本节，再读安装命令。不要依据旧聊天、旧 README 或安装脚本自行开始安装。**

1. **在新电脑安装任何软件、下载任何依赖或模型、决定任何保存位置之前，必须先询问本人并取得明确答复。** 包括项目目录、解压/克隆位置、Python/JDK、虚拟环境、模型、音源、缓存、实验输出和快捷方式位置。举例路径不等于本人已同意。
2. 提供具体清单让本人批准：准备做什么、版本/来源、预计占用（无法确定就说明未知）、保存位置、是否修改系统；不要把“迁移项目”理解为对所有后续下载和安装的无限授权。
3. 未获批准前，仅在本人已提供的现有位置只读核对文件、版本、磁盘空间和需求。不要先创建临时安装目录、自动克隆、运行 pip、运行安装器，再补问。
4. 每小时自动开发任务 **semanticsirenlab 已由本人要求关闭，状态 PAUSED，且已回读确认**。不要自动恢复、重建计划任务、另建定时器或继续四天无人值守安排。旧文档里“每小时保留至12月2日”的要求已被这条更新覆盖。
5. 不自动开启麦克风、录音或播放音频。默认允许低音量输出不等于允许启动自动播放。真实试听、耳机、外部音乐控制和硬件实验需本人参与。
6. 保留当前代码、模型、旧包、失败记录、实验协议和原始数据。不要重建项目、回滚、删除或清理文件，不修改 FRC、无关项目、系统安全设置、驱动、全局 PATH/JAVA_HOME、系统主音量。
7. 研究训练后来已有条件授权，旧“绝不训练”不是最新研究限制；但本次是迁移交接，不授权新机直接训练、下载或更换默认模型。先完成获批准的迁移，再确认后续研究工作。
8. GitHub 仓库目前 **公开**。未经具体审查不要上传任何文件；禁止上传模型权重、检查点、音频、私人音乐/录音、凭证、虚拟环境、带签名下载响应或私人路径。本文件目前只写入旧机项目，**未提交、未上传**；要带到新电脑须本人批准复制位置/方式。

本人提出新指令时优先于本文。本文与早期历史说明冲突时，以本文标明的实际检查点和本人最新指令为准；不要悄悄修改旧协议或旧结果。

## 2. 项目目标与当前检查点

目标：电脑麦克风实时监听外界交通警告声 → AI 检测警笛/汽车喇叭 → 在所选耳机播放独立提示音 → 降低音乐 → 警告结束平滑恢复。仅为室内受控研究原型，不是道路安全保障。

- 当前开发版：**0.9.1-development + D132**，正常启动入口为项目根目录 **StartDetection.cmd**，默认进入 Live。
- Java：源码以 **--release 17** 编译，当前 JAR 共146个 class，major61。本机曾以 Java17 和 Java25 做相关验证；新机仍未验证。
- 默认检测：官方原版 YAMNet Keras CPU，Siren 索引390、Car Horn索引302。
- 当前开发 JAR：`build/SemanticSirenLab.jar`。
- 本次只读实测 SHA256：
  `e96d7681a66bbbc300a9e3840a5b80bacf805b5d3f59f23685ce1e096ae5710f`。
- 旧机最后已提交源码：
  `3ad452e58024f669a395781c615ae929bf22b9a4`。
- 最后已核验公开快照：
  `94c2cf7f30220a2836fc5b25cb5290ad36e59d29`，
  仓库 [ky0o0/SemanticSirenLab](https://github.com/ky0o0/SemanticSirenLab)。
  依据旧机 `BACKUP_STATUS.json`；不能直接把该文件视为新机已同步证明。
- 本地开发历史与公开快照是两条不同历史，不能直接比较提交号判断源码缺失，更不能把旧本地 main 强推到公开仓库。

### 中断处必须区分的两种“完成”

E130 音源取得任务在关闭自动任务前自然结束了一轮：

|范围|实际状态|
|---|---|
|取得程序报告的训练音源|132/180，每源一片，当前轮40请求；程序已结束，最后状态 deferred|
|已经独立增量核查的训练音源|112/180；新20全解码、原MD5/SHA、原fold和标签核查通过|
|112阶段总大小/原片时长|67,906,486字节 / 315.87050460600904秒|
|新增加的113–132部分|取得程序已验收，但**独立增量复核尚未执行**，不得写成132份独立验收通过|
|验证集/测试集音频|0/36、0/36|
|E131真实特征提取/训练|尚未开始；不是已训练模型|

最后未提交的取得记录：
`research/data/us8k-transfer-data-e130/train-attempt-1796122159730966400.json`。

最后已核查的父记录：
`research/data/us8k-transfer-data-e130/train-attempt-1796114754327591100.json`；
父证明：`research/verification/us8k-transfer-data-e130/train-progress-112.json`。

**AGENTS / TASK_SPEC / TASK_QUEUE / DEVELOPMENT_STATUS 顶部目前仍写112。** 这是独立验收检查点，不代表132个本地原文件没有取得。本次没有为了交接运行新实验、补核查或改写这四份文件。

旧机工作区已有未提交的 `AUTOMATION_LOG.md`（含停用自动任务记录）和上述132取得记录。本文为本次新增文件。新 Codex 不应根据远程112的状态盲目重下这20个文件，也不应根据本地132的数字提前训练。

## 3. 当前页面与实际功能

|页面|用途与已实现能力|
|---|---|
|Live|默认主页；手动麦克风/输出设备选择、开始/停止、模型准备/失败/重试状态、真实分数/阈值/警告、内置音乐降音恢复、低音量输出和静音。上下可拖分图：上图是真实PCM RMS/峰值dBFS，下图是真实YAMNet分数；共时间轴、游标、跟随最新、图层开关|
|Simulation|由旧Live模拟区迁移；14预设和自定义环境/音乐、完整模拟、结果WAV生成、原始音乐/环境/结果独立试听与进度、五听觉模式、同轴声级图与完整分数图、阈值线、警告标记与阴影独立开关、导出|
|Test|本地文件导入、真实推理、原始/结果与波形/频谱比较、保存/导出；保留既有检测与研究流程，旧提取研究代码也保留，不将分类分数当成提取音频|
|Experiment|已保存的研究入口、参数与实验任务；真实输出和记录，不生成虚假演示数据|
|Results|历史结果、统计/图表、CSV及研究资料查看；没有测到的指标为空，不补成0|

其他已实现事项：

- 中文、日文、英文及深浅主题，窗口缩放；长任务离开 Swing UI 线程。
- 默认阈值 Siren=0.20、Horn=0.20，连续确认窗口=1，保留手动调整。
- 默认固定降音为**振幅增益乘0.5**（约-6.02dB，不是声级减半），恢复2秒，共享提示冷却8秒。
- 固定比例与自适应降音均保留；**目前自适应按降噪后残余环境模拟声级计算，属于文件模拟，不能声称真实Live已具备耳内自适应声压控制**。
- 默认低实体音量、可选 Mute，启动不自动播放；TestMode不再强制静音。急停、故障停止、恢复音乐及资源释放机制保留。
- 内置音乐播放器真实处理PCM；Windows选定应用会话音量控制的桥接代码也已实现，使用Core Audio会话，不降低系统主音量。Spotify/浏览器真实实播和恢复仍待本人验收，不能承诺所有应用/独占模式都有效。
- “开始完整模拟”是先真实分析/生成，再试听；匹配旧结果可缓存重放，并明确没有新AI推理。生成结果本身不自动播放。
- 模拟音乐严格与环境音同长；环境结束音乐停止。原始音乐文件可以更长，自定义导入仍保留。
- 模拟五模式：不戴耳机；被动隔音无音乐；ANC ON无音乐；ANC ON+音乐；ANC ON+音乐+AI。共音源/时间轴/参考电平，不能分别归一化制造效果。

**当前“已实现”不等于已完成 ThinkPad/真实耳机验收。** 默认值可能被用户保存偏好覆盖；迁移时不要复制旧设备ID/播放会话ID或强行覆盖本人设置。

## 4. 软件架构与目录地图

### 4.1 实时检测数据流

```text
本人明确开始麦克风
  → Java Sound 输入PCM（应用管线44.1kHz，常规20ms输入块）
  → 真实PCM电平统计 / 有界环形分窗
  → 42998帧上下文（约975ms），21168帧hop（480ms）
  → 有界待推理队列（来不及处理会记录跳窗，不无限积压）
  → Java WarningBackend 租用持久 WarningRuntime
  → stdin/stdout 本地二进制 YD01 管道，无云端推理
  → Python单声道/重采样16kHz → 官方YAMNet CPU
  → 真实Siren/Horn分数、推理/重采样/资源数据
  → WarningState 连续确认/迟滞/保持/共享冷却
  → WarningAudio独立提示 + 内置音乐增益
  → 可选SessionVolume仅控制本人选定Windows音乐会话
  → Live电平图/分数图/状态
```

上图电平是未校准 dBFS，不是 dB SPL/dBA。实时标量显示队列有界，麦克风波形不长期保存。模型错误、序号/格式错误和旧代次回调有处理，不能静默把旧分数送给新会话。

软件启动后后台预加载并预热；**不打开mic或播放设备**。Live/Test/Simulation共用 `DetectorService`。Stop结束检测会话、保留模型实例；关App释放自己的模型进程、线程、管道与音频线路。模型未就绪必须显示等待；失败通过明确重试恢复。

### 4.2 文件模拟数据流

```text
原始环境（降噪前的模拟外部麦克风输入）
  → 真实YAMNet → 保存scores.csv
  → Java真实警告状态机 → 提示事件/音乐增益包络
  → Python耳机公开频响衰减近似 + 假设参考声压
  → 同帧五模式WAV / 声级CSV / 图表 / 播放进度
```

ANC近似只计算听者残余环境声，不能先把输入降噪再冒称外部mic检测。多个声级按声学能量计算；声级模拟与实体播放音量独立。模拟不是Sony固件、实物耳内测量或道路效果证明。

实际模拟入口为 `backend/hearing_simulation.py`，频率衰减数据是 `config/xm6-isolation.json`；方法/误差见 `docs/HEARING_SIMULATION_V070_ZH.md`。当前使用LTT Labs公开XM6图的31个对数频率锚点（B&K5128、右耳罩、五次重戴平均、90dBA粉红噪声、最大ANC、图示版本01）；被动与ANC分别插值/滤波，不用统一dB衰减。SoundGuys图当时未成功取得，**没有使用其数值曲线**。已有像素估读、插值和FIR误差报告，不是个体佩戴误差保证。45秒城市混合的完整成分与构造在 `research/data/city-n80/protocol.json` 和 `manifest.json`，不能根据图上预设插入时刻伪造AI检测。

### 4.3 主要代码位置

|路径|职责|
|---|---|
|`java/src/lab/Main.java`|入口，检测/旧提取模式分流|
|`java/src/lab/DetectionWindow.java`|当前五页检测App总控、文件/音乐导入、预设、播放及状态|
|`DetectorService.java`、`WarningRuntime.java`、`WarningBackend.java`（同目录）|持久模型、独占会话、进程通信和生命周期|
|`DetectionEngine.java`、`WarningWindowBuffer.java`、`WarningState.java`|采集、分窗、状态机|
|`LiveMonitorView.java`、`HearingView.java`、`HearingTimeAxis.java`|Live/模拟图表与共时间轴|
|`WarningAudio.java`、`SimulationRender.java`、`SessionVolume.java`|PCM播放/提示/渲染/外部应用会话|
|`backend/detection_worker.py`、`backend/yamnet_backend.py`|默认YAMNet协议和推理封装|
|`backend/litert_detection_worker.py`、`backend/litert_yamnet.py`|可选同图Float LiteRT|
|`native/AudioSessions.cs`、`scripts/audio_sessions.ps1`|Windows Core Audio会话桥|
|`scripts/`、根目录`*.cmd`|安装、编译、检查、研究、导出和迁移入口|
|`tests/java/`、`tests/test_*.py`|针对性测试，部分需模型/音源/编译器，不能一律当成纯只读|
|`vendor/`、`config/`|第三方源码/固定清单、运行/研究/公开策略、预设清单|
|`samples/`|原录音及人工混合，清单通常在Git，音频一般不在Git|
|`experiments/`、`research/data/`、`research/protocols/`|已保存输出、公开研究数值、预声明方法|
|`research/verification/`、`research/source-snapshots/`|核查证据、精确源码/输入字节快照|
|`docs/`、`research/figures/`|中文/日文研究、学习资料、图与真实界面截图|
|`build/`|当前JAR和FlatLaf依赖；Git源码不保证携带编译产物|
|`.venv*`、`.runtime/`|本机环境/工具/模型/私有音源与检查点等，不能整目录当便携环境复制|

上表没有目录前缀的Java类均位于 `java/src/lab/`。旧 `LivePanel.java` 等也可能属于保留的Semantic Hearing路线，不要看到“Live”类名就误改旧架构。早期ARCHITECTURE中的自行车、SH02、默认输出OFF等文字是历史，当前默认检测按本节。

## 5. 运行环境与依赖

### 5.1 当前旧机环境与目标要求

- Windows桌面；现有本地Python是 **CPython3.10.11，64位AMD64**。新ThinkPad具体Windows版本、CPU架构、内存及设备未知，必须先只读确认，不能假定所有ThinkPad都与旧机相同。
- 应用Java17兼容；源码启动脚本查找 **JDK17+编译器**，仅JRE可能不够。旧机相关验证为17.0.21.1+2与25.0.5.1+2-LTS。
- 不需要RTX5060、CUDA或训练GPU才能运行正常检测。优先CPU，不能以旧台式机结果承诺ThinkPad性能。
- Swing + FlatLaf **3.8**，清单 `vendor/ui-manifest.json`，产物依赖在 `build/lib/flatlaf-3.8.jar`。
- 优先电脑麦克风、3.5mm有线耳机（原计划Sony WH-1000XM6）。耳机ANC由耳机控制，软件AI开关不控制ANC。

### 5.2 环境隔离，不能混装

|环境/锁文件|职责及主要固定版本|
|---|---|
|`.venv-yamnet` / `requirements-yamnet-lock.txt`|**核心检测必需**，49项固定版本；TensorFlow/TensorFlow CPU/Intel 2.15.1、Keras2.15.0、NumPy1.26.4、SciPy1.11.4、SoundFile0.12.1、psutil5.9.8。以完整锁文件为准，不自行删掉Windows元包|
|`.venv` / `requirements-inference.txt`、`requirements-lock.txt`|旧提取/部分研究工具；NumPy1.24.4、SciPy1.10.1、SoundFile0.12.1、psutil5.9.8、torch1.13.1+cpu。不是运行新检测必须先装全套PyTorch|
|`.venv-litert` / `requirements-litert-lock.txt`|可选研究，14项带wheel哈希锁，ai-edge-litert2.4.1等；非默认|
|`.venv-efficientat` / `config/efficientat-research.json`|可选对照；torch1.13.1+cpu、torchvision0.14.1+cpu、torchaudio0.13.1+cpu、requests2.32.5。现有脚本以.pth只读复用旧核心环境，不是可直接搬动的独立环境|
|`requirements-research.txt`|绘图等研究依赖，matplotlib3.7.5等；不因只运行Live就先安装全部研究栈|

不要把两个不同NumPy/SciPy环境合并，不执行无约束 pip upgrade。旧venv的 `pyvenv.cfg` 含旧电脑绝对路径，**必须在获批准的新目录重建，不直接复制旧venv使用**。安装失败先保存错误并报告，不自动改变固定版本或改系统设置。

### 5.3 安装/启动脚本有副作用，先审批

- `DetectionSetup.cmd` → `scripts/setup_detection.ps1`：可能下载固定Python3.10.11、创建检测venv、下载YAMNet/安装依赖、必要时取得JDK、编译App。
- `DetectionPortableSetup.cmd`：跳过Java编译，仍可能下载Python、模型并安装依赖。
- `scripts/setup_yamnet.ps1`：除了安装，还会隔离错误旧环境/过期元数据；未经批准不要运行它整理新机文件。
- `StartDetection.cmd` → `scripts/start.ps1`：JAR缺失/源码较新时会自动编译；编译会调用 `fetch_ui.ps1`，缺FlatLaf时会下载。因此**启动命令不能在未批准下载时盲目执行**。
- `scripts/build.ps1`：重建时会清理生成classes目录。此交接没有执行；新机不能绕过本人“先询问”的要求。
- `CheckDetection.cmd`：现有环境和模型检查 + 设备枚举，不打开音频流；它也依赖现有JDK和项目venv。
- `TestDetection.cmd`：会编译、创建测试输出并进行真实推理/静音GUI构件检查，可能间接取得UI依赖；不是单纯只读检查。
- `PrepareDeveloperTests.cmd`、`TestJava17.cmd`、各Setup/PortableSetup入口可能下载工具；先读源码和获批范围。
- PowerShell入口含进程级ExecutionPolicy参数不表示可修改系统策略；不要擅自全局放宽执行策略或关闭安全机制。
- 新机缺VC++运行库等系统依赖时先询问本人，不能静默安装。

## 6. AI模型：来源、校验、用途

### 6.1 当前默认：官方YAMNet

- 固定源码提交：`c14bf9ad91962cf189f9f58db2132c06247fcd53`。
- 清单：`vendor/yamnet-manifest.json`；代码Apache-2.0，权重许可说明与代码分开记录，不能据此承诺可再分发。
- 官方权重地址：[yamnet.h5](https://storage.googleapis.com/audioset/yamnet.h5)。
- 本项目固定SHA256：`13c3308955bbfaef262f175ac9c40e47b134573a93984f009220dd7cc12a1744`。
- 预期位置：`vendor/yamnet/yamnet.h5`；清单还固定params/features/yamnet.py、类表、许可等源码。
- 单声道16kHz，521类；应用取390/302，至少约975ms上下文，hop480ms。普通双声道先变成分类输入；复制单声道不是双耳录音。
- YAMNet是分类模型，不输出分离音频，分数不能当成校准概率/人工真值。
- 默认CPU单线程推理设置由封装设置，不要求GPU。
- 获本人同意后可选择搬运旧机已验证权重或按清单重新下载；两者的保存位置都必须先确认。清单哈希来自首个官方HTTPS资产的本地固定值，不是作者数字签名。

### 6.2 Float LiteRT：研究备选，不自动替换

同一官方HDF5原图全浮点编译，与早期下载的另一量化移动资产不是一回事。使用独立venv和生成资产/身份校验。相关 `SetupFloatLite.cmd`、`StartFloatLite.cmd` 只能在批准后使用。已有数值对照和启动结果保留，不因启动快就自动替换默认。

### 6.3 Semantic Hearing：暂停优化，完整保留

- 用途：旧双耳目标声音提取；不是当前警告分类主路径。
- 官方源码提交：`07e9786c7a741f0a7c722dcde66a2679ca068c50`。
- 官方权重：[39.pt](https://semantichearing.cs.washington.edu/39.pt)；
  SHA256 `f0328655691378a65516ec08add170bcf474ba41bb2d475af7a7c63bf2478a21`。
- 清单 `vendor/manifest.json`，旧 `Setup.cmd` 安装路线及原版源/配置/研究均保留；本次不重新安装、不训练或改这个模型。
- 原路线44.1kHz双通道，原生416帧约9.433ms；832合并块约18.866ms。不要把这些延迟与YAMNet975ms窗口混用。
- 原模型/权重网络未因桌面App开发改动。不要让一般检测迁移额外下载它。

### 6.4 EfficientAT与专用头研究

官方仓库 [EfficientAT](https://github.com/fschmid56/EfficientAT)，固定提交 `a425fdce92572e602a1d5634799bd9f1f2efa806`，MN04/MN10权重URL、完整SHA和环境记录在 `config/efficientat-research.json`。代码MIT不等于已经单独确认权重/训练数据全部再分发权。只本地研究，不在公开Git上传权重。

EfficientAT尚未证明综合优于默认YAMNet。E115旧后验小头测试12/13、原版13/13，未改善；该13条测试已用过，不能反复调参冒称新留出。E131是后续新数据上的1024维embedding对521维posterior的独立10类线性头研究，**还没真实训练，不能说已经交付交通专用模型**。

## 7. 演示音频及如何迁移

### 7.1 默认音乐

文件名：**alexgrohl-pop-music-478803.mp3**。

当前代码只自动查找当前Windows用户的 `Downloads` 和 `Music` 目录下这个精确文件名；不是全盘扫描。找不到就手动导入，不重复下载。新用户目录改变后不沿用旧绝对路径。本人须先决定音乐保存位置，再复制自己已有文件或选择自定义音乐。音乐不在公开Git/源码包中，不能因可下载就当成可公开再分发。

实体播放默认低增益；模拟设置80dB之类的数字不应提高设备音量。

### 7.2 14种预设

目录/时长/真实录音或人工混合的权威清单：`config/preset-audio.json`。本次只读确认旧机14条引用的音频均存在，未播放、未重新计算SHA或重新推理。

|ID|显示内容|秒|类型|
|---|---|---:|---|
|city_four_horns|城市交通·4段喇叭（当前默认）|45.000|人工混合|
|japan_kyoto|日本救护车·京都|15.511|录音预览|
|japan_chiba|日本警笛·千叶街景|22.033|录音|
|japan_kyoto2|日本救护车·京都另一录音|10.031|录音|
|esc_siren|其他紧急车辆警笛|5.000|录音|
|car_horn1|汽车喇叭·尖短型|5.000|录音|
|car_horn2|汽车喇叭·另一音色|5.000|录音|
|engine1|发动机与车辆背景|5.000|录音|
|rain|雨声|5.000|录音|
|wind1|风声与雨打玻璃|5.000|录音|
|crowd|人群交谈背景|12.816|录音|
|city|城市交通街景|29.466|录音|
|h0-b0-d960-s15|960ms喇叭+发动机|6.000|人工混合|
|h0-b0-d120-s15|120ms喇叭+发动机|6.000|人工混合|

名称是保存的显示名称/来源描述，不代表所有事件经人工逐帧确认；城市、人声、风声等也不能直接当成确定无警笛负样本。部分旧预设说明仍提“两个确认窗口”，当前默认是1，研究比较时按实际参数而非这段历史文案解释。

关键文件：
- 默认45秒：`samples/city-warning-n80/city-four-horn-excerpts.wav`，是交通录音和喇叭真实成分的人工混合，不能称单次街道实录。
- 日本默认历史预览：`samples/japanese-ambulance-preview.mp3`。
- 来源、作者、许可、SHA及混合参数在上述预设清单、`samples/dataset/manifest.json`、`samples/detection-hop-v054/manifest.json` 等引用清单及DATASET中；含CC0/CC BY/CC BY-NC等不同条件，不能一概写成公有领域。

旧机项目父目录已有：
**SemanticSirenLab-preset-audio-v0.7.0-14-scenes.zip**，9,188,713字节。
这是14场景包；另有较旧 **SemanticSirenLab-presets-v0.6.2.zip**，5,118,242字节，不要误用旧13场景包替代新默认。

获本人批准复制来源和保存位置后，可用 `RestorePresetAudio.cmd` 接收14场景ZIP；先检查目标清单和恢复脚本的路径/SHA保护，不覆盖未知现有音频。这个包只本地受许可条件使用，不能上传公开仓库。新机没有音频时，源码中的菜单名称不等于已经具备可播放文件。

## 8. 已完成研究与主要证据

不需要重读聊天；按以下主题定位，不为迁移重复运行有效旧实验。

|主题|真实结论/边界|入口|
|---|---|---|
|D112冷启动/复用|后台预载+Stop保留模型；Keras重开准备中位数15214.747→3.121ms，软件重开首提示16223.200→1013.737ms；初次准备仍约15.857s|docs/MODEL_STARTUP_D112_ZH.md|
|Float对照|新生命周期初次准备约1.448s，重开3.370ms；同一实验每格3次、小样本台式机，不是ThinkPad或声学响应|同上及保存CSV|
|D132异常恢复|修复空队列模型死亡不归还会话、两种清理窗口显式retry丢失；Java17/25各20组，共40组通过|docs/MODEL_RECOVERY_D132_ZH.md；research/verification/idle-worker-d132/accepted-r1.json|
|D111虚拟采集|跨提示门控读取恢复缺窗问题已复现并修复；虚拟PCM/数字协议证据，不是真实回声消除|docs/CAPTURE_RECOVERY_D111_ZH.md|
|D108阈值|Horn0.10/0.20可改变越线与首次软件激活；无真实标签不能据此报准确率/FPR/FNR，默认0.20保留|docs/HORN_THRESHOLD_D108_ZH.md|
|D109冷却/门控|理想策略及边界分析完成，不是硬件提示回声实测；不直接照理想结果改默认|docs/COOLDOWN_D109_ZH.md|
|EfficientAT E113–E122|多条件、原版官方实现对照、MN10短窗高分异常、上下文控制与失败保存；无替换默认的充分证据|docs/EFFICIENTAT_E113_ZH.md；docs/PERIODIC_CONTEXT_E122_ZH.md；RESEARCH.md|
|E129短声位置|16源×3放置、1440窗引用/610不同输入；有60ms喇叭失败。派生放置不是独立真实录音或现场检出率|docs/US8K_PHASE_E129_ZH.md|
|E130/E131|来源隔离数据取得和迁移头方法准备，尚未真实训练|docs/TRANSFER_DATA_E130_E131_ZH.md；docs/LEARNING_EMBEDDINGS_E131_ZH.md|
|E133源码迁移|Git换行曾破坏固定原字节指纹；现以文件级.gitattributes保留backend包装器原字节，13输入守卫已验，不是完整ThinkPad验收|docs/GIT_BYTE_PINS_E133_ZH.md|

“模型前向耗时”“软件内部等待/首警告”“实际声学端到端延迟”必须分开；D112软件请求计时没有真正发声，不是1秒耳内警告保证。模型构造器原本已有零输入预热，不能把原有预热重新宣传为新增。

## 9. 尚未解决/未验证事项

1. **ThinkPad从零安装和当前开发版迁移**：未实际完成；CPU/RSS、设备格式、睡眠唤醒、热插拔、缩放/DPI均待新机确认。
2. **D132当前GUI**：两次Java17/25窗口只抓到空白客户区/系统框，无法确认应用按钮操作。两个自有计时窗口正常关闭，不是GUI验收通过。旧阶段有真实GUI证据，也不能替代最新修改验收。
3. **真实麦克风/WH-1000XM6/蓝牙/3.5mm**：未完成本人硬件和听觉验收；蓝牙可能有模式/延迟差异，需实际检查，不能只凭文件推理通过。
4. **提示自反馈/音乐回声**：目前门控会暂停并重建上下文，提示尾350ms后还需约975ms新上下文，有盲区；不是AEC，不能承诺消除音乐回声。
5. **共享8秒冷却**：冷却内另一个类别可能触发降音但没有新提示；持续警告不反复提示。实际效果/策略研究保留，不据理想推演就改生产默认。
6. **外部应用音量**：桥接已做协议/故障等数字检查，Spotify、浏览器实际会话、设备切换及异常后真实音量恢复待本人低音量验证。
7. **模型能力**：短促、重噪声、低分警告可能漏检；原始分数不可靠地等于事件概率。没有独立可靠标签，不能报告真实现场漏报率/误报率。
8. **模拟耳机/分贝**：公开实验室曲线的频率衰减近似不是本人XM6佩戴/密合/个体耳道测量；未校准不能称真实耳内dB SPL/dBA。实时dBFS与模拟声压不可混淆。
9. **Semantic Hearing旧问题**：高SNR SI-SDRi下降、汽车喇叭削弱和参考含背景等历史调查保留，提取优化暂停；不能在无干净参考的真实录音上补造SI-SDR。
10. **研究恢复材料**：公开源码没有本地权重、音频、完整521矩阵、特征/训练检查点；只有公开CSV不能声称可继续所有训练。需本人批准选择性迁移，不能复制整个.runtime代替环境重建。
11. **一次慢加载夹具6秒超时**：原因未确定；独立旧/新约4.5秒且最终测试原限时通过。失败记录保留，不能抹掉或当成YAMNet加速证据。
12. **Android**：非关键研究方向，不能把当前Windows源码说成已有完成的Android产品。本轮没有为Android安装SDK或构建移动包。

## 10. 最新源码、稳定包与迁移材料

### 10.1 不要把旧包当成最新软件

项目父目录已有 **SemanticSirenLab-source-v0.9.1-D111-20261201.zip**：
- 来源冻结：`aeae9a569794359a457dd96c095de33c0a28f046`，5670文件；
- 73,410,091字节；
- SHA256：`7401ce75f6fe54330057d0b2d087c8b3db1841590de1541573ae21a42f59562b`；
- 历史CRC/公开审查/精确研究文本/扩展路径解包核查通过；
- **不含D132与E121之后研究，不含本文、132阶段记录或本机环境/权重/音频。**
- 证据：`research/verification/capture-d111b/delivery-source.json`。

0.7.3源码/数据/原生稳定包和E118-r2等旧成果保留；当前开发版尚未统一完成新版GUI验收与打包。不要覆盖旧包，不拿包名0.9.1就断言等于当前JAR。

**继续当前开发应以最新已审查Git源码 + 本次本地交接增量为准。** 本文不新打包、不提交或推送。若本人只拿走旧ZIP或只克隆当前远端，本文与132阶段增量都不会自动出现。

### 10.2 由本人批准后选择性迁移的清单

|材料|必要性/处理|
|---|---|
|当前源码、脚本、锁文件、vendor源码/清单、config、docs、公开research数值/协议/核查|核心；保留.gitattributes和历史来源说明|
|本文、未提交AUTOMATION_LOG、132阶段attempt|最新交接增量；复制后只读核对，不自行丢弃未提交文件|
|当前开发JAR与匹配的FlatLaf|若本人批准复制已编译构件可减少重建需求；要校验哈希，不能用JAR替代源码|
|14预设音源包、本人已有alexgrohl音乐|演示所需，独立本地复制，先确认保存位置和许可；不公开上传|
|官方模型资产|经本人批准，可校验后复制或重新下载；不复制旧venv|
|E130原WAV和取得恢复材料|仅继续研究才需要，见下一节；私人/带签名响应不要入Git|
|旧稳定包与本人需要的历史结果|保留回退和发表依据；按本人指定空间选择|
|.venv、.venv-yamnet、.venv-litert、.venv-efficientat、旧Java/Python工具目录|不是可用迁移环境，正常应重建；本次不会删除旧机任何文件|
|凭证、GitHub Token、个人偏好、麦克风/应用会话ID、私人导入缓存|不随通用交接包复制，不写入公开仓库；新机本人登录/选择设备|

不要直接整拷整个 `.runtime` 或整个用户目录。若要保留旧研究检查点作恢复，作为获批的本地研究资产逐项复制并校验；不要假装这些目录能替代新机环境。

## 11. 新 ThinkPad 迁移步骤（审批后才执行）

### 第一步：先询问，暂不安装/下载/写目标位置

建议向本人一次提出具体、简短的确认清单：

- 新项目源码、模型/依赖、音源/音乐、研究数据分别放在哪里？短的可写ASCII路径能减少现有长路径/原生启动问题，但必须由本人选择，不能默认建立C盘目录。
- 采用“现有文件复制”还是“从Git取得源码并补本地增量”？由本人提供已批准位置的材料。
- 是否同意准备核心检测所需JDK17+、Python3.10.11、锁定TensorFlow依赖、YAMNet和FlatLaf？哪些已安装或有离线资产，先复用而非重复下载。
- 是否只迁移可运行检测/演示，还是同时迁移未完成研究、旧提取和可选模型？不为Live自动安装所有研究环境。
- 哪些测试输出目录可写？本轮先数字/静音验证，真实音频操作由本人参与。

这不是要求本人重新解释整个项目，而是遵守本人对新电脑安装、下载与保存位置的明确控制。

### 第二步：批准后接收并只读核对

确认项目根有 `StartDetection.cmd`、`java/src/lab`、`backend`、`requirements-yamnet-lock.txt`、`vendor/yamnet-manifest.json`、`config/preset-audio.json` 及本文。先记录源码来源/版本和Git工作区，再决定缺项；不要因构件缺失就误认为要重新创建项目。

只使用已安装工具核对CPU架构/Windows、JDK含javac与版本、Python与位数、可写空间。无需调用缺失的软件安装器来“检查”。

Git默认分支的公开快照与旧本地主历史不同；禁止强推、重写历史、强行pull或覆盖本人修改。官方vendor/固定源码的换行和协议哈希不能自行重算来强制通过，尤其 `backend/yamnet_backend.py` 的文件级字节属性。

### 第三步：仅执行获批准的环境准备

核心正常顺序为 `DetectionSetup.cmd` → `CheckDetection.cmd` → 基本检测验证 → `StartDetection.cmd`。这是步骤说明，不是让新 Codex现在自动执行。

先检查这些入口的实际下载/目录/编译副作用是否属于本人已批准范围；若会增加新组件或写到新位置，先停下询问。若已有JDK/固定Python/已核模型，合理复用。保留错误和现有文件，不自动升级依赖解决兼容性。

### 第四步：批准音源/音乐位置后恢复演示材料

恢复14场景包与本人已有音乐；检查清单引用文件、时长和SHA。默认为45秒城市四喇叭人工混合，可切日本警笛。未获试听授权时主动Mute，所有操作不打开实体音频设备。

### 第五步：有针对性地验收

- 环境/官方模型完整性先查；CheckDetection只枚举设备，不等于录音成功。
- 既有许可录音做一次必要真实推理，检查分数、时间、保存结果、错误处理与Stop资源释放。
- 对最新D132做准备/失败/显式重试/停止再开始的相关检查；可参考 `TestPersistentModel.cmd` 和已有故障用例，先审查入口依赖与写入位置。
- GUI亲自确认Live默认页、五页切换、双图拖分、实际数据与空缺区、阈值一致、结果生成和导出。界面截图应只含本项目，未经审查不要上传。
- 图形抓取再次空白时如实标未验证，不重复空转，不改系统图形/安全设置绕过。
- 实体mic/耳机/低音量提示/音乐恢复/外部会话实验由本人另行确认参与。电脑枚举通过、文件AI通过、虚拟PCM通过均不能代替硬件验收。
- 按风险选择相关回归；迁移核心环境完成后再做一次适当整体验证，不每个小修重测整个App或重跑历史大矩阵。
- 全部结果保存到本人批准的新目录，明确“ThinkPad新测”与“旧台式机历史”，不覆盖旧CSV。

### 第六步：本人批准后创建新桌面入口

`CreateDesktopShortcut.cmd` 应指向新源码项目的 `StartDetection.cmd`，不指向固定便携包。先确认项目和桌面位置，移动项目后需重建入口。不要把旧.lnk里的旧用户路径直接复制当作有效快捷方式。

### 第七步：只在本人要求时恢复继续开发/调度

每小时任务当前已暂停；迁移成功不构成自动恢复授权。新电脑是否继续研究、何时开始、是否新建自动化，均由本人决定。

## 12. 如果以后继续E130/E131，应从哪里恢复

以下是未来恢复说明，本次没有执行，且受第一节的新机权限限制。

1. 将本地原WAV、必要恢复清单与本文移到本人批准的位置；旧文件主要在 `.runtime/us8k-e130/train/`。公开Git没有这些WAV。
2. 取得阶段132的20个新增原文件尚需独立核查。现有工具：
   `scripts/verify_transfer_increment_e130.py`。
   其current应是132的attempt，previous应是112的attempt，proof应是train-progress-112.json；输出新命名train-progress-132.json，禁止覆盖旧证明。工具需要原资产和现有Python依赖，新机未准备齐就不要伪称验收。
   为保留旧字节级证据链，112父记录及证明的原始字节副本另在 `research/source-snapshots/us8k-transfer-data-e130-r2/attempt-112.json` 和 `proof-112.json`。Git检出可能改变一般文本换行；先核对实际SHA，必要时在本人批准的研究恢复目录使用这些原字节副本，不修改旧哈希或覆盖未知文件让守卫强行通过。132未提交记录需从旧机原样带走，本次没有新建其快照或验证报告。
3. 这项复核通过后，余48训练原片，再36验证；测试36仍留出。当前工具禁止取得测试。若搬运不完整，保留缺项记录，获本人下载许可后才按原顺序补。
4. 活动运输协议：`research/protocols/us8k-transfer-data-e130-r2.json`。r1是未修改父协议，E131固定的数据任务身份仍用r1；不能为了脚本版本变化改旧哈希。
5. 原始选择是252个fsID、一源一片；原fold1–6训练180，7–8验证36，9–10测试36。E127已知来源/跨fold谱系排除和E12916个已探索来源排除保留。未知作者/录制别名/预训练重叠仍未证明；不能只说“不同文件名所以独立”。
6. 每滚动小时最多40请求、间隔至少4秒，429至少等待1小时并尊重更长服务器要求；原WAV上限8MiB、完整作者推荐MD5精确匹配。不得清空 `.runtime/us8k-e130/http-state.json`、换身份/端点绕限、改头/转码近似放行、删失败换容易样本。迁移恢复时也不要以新机器为由重置同一研究的限流历史；先核实际时间/状态。
7. 官方CSV、原MD5索引与E127筛选元数据原来保存在 `.runtime/us8k-e126/`、`.runtime/us8k-e127/`，属于需要按协议校验的本地研究恢复材料；不获批准就重新下载。
8. **训练180与验证36全部齐备后**，E131先固定0.8增益对全部训练/验证音频做范围预检；再同一次原YAMNet前向取得1024 embedding均值与521 posterior均值。不能拿当前部分132条凑训练。
9. 现有 `scripts/yamnet_embedding_transfer_e131.py` 使用检测venv提取、主venv拟合两个独立10类线性softmax头。固定seed20261201、Adam学习率0.01、L2=0.001、训练集标准化、类别平衡、验证早停50、最多1000步、每25步完整优化器检查点；不更新骨干权重。
10. 中断恢复使用原来源特征/检查点哈希，已完成步骤不重训。音频、特征、权重、检查点只本地。两头验证选模锁定后，E132再固定测试方法/核锁，才能另行获准取得原测试36；不能看测试调参。
11. 当前主导类别标签支持有限的片段分类比较，不是穷尽交通事件标注。8类其它主导声不是绝对无Horn/Siren；不编造现场准确率、遗漏率、误报率或人耳评分。

开发文件修改仍遵项目独占 `scripts/development_guard.py`：先status/acquire，5分钟内renew、阶段assert，只释放自己token；有别的租约或活跃任务不抢占、不kill。**这不替代新机的本人审批**。本次文档工作所用租约会释放，不携带旧token到新机，不把过期租约当成有活跃开发。

## 13. 后续Codex的最短阅读顺序

1. 本文第1、2、10–12节：审批、132与112差异、未提交增量、迁移材料与恢复点。
2. `config/publication-policy.json`、`PUBLICATION.md`：公开仓库边界。旧GITHUB_BACKUP/迁移历史中“私有仓库”已过期。
3. `AGENTS.md`、`TASK_SPEC.md`、`TASK_QUEUE.md`、`DEVELOPMENT_STATUS.md` 最新检查点及 `AUTOMATION_LOG.md` 停用记录；只读必要段落，不反复扫描整个项目。
4. `docs/MODEL_STARTUP_D112_ZH.md`、`docs/MODEL_RECOVERY_D132_ZH.md`、`docs/CAPTURE_RECOVERY_D111_ZH.md`：当前运行机制与修复。
5. `MIGRATION.md`、`ARCHITECTURE.md`、`README.md` 用作历史补充，注意旧版号/旧默认静音/旧禁YAMNet/旧13预设/旧自动任务条款。
6. 需要研究时再读E130/E131方法、RESULTS/BENCHMARK/DATASET/RESEARCH及对应协议、CSV，不从聊天重新猜实验规则。

学生学习资料：`docs/DETECTION_CODE_GUIDE_ZH.md`、`docs/LEARNING_HEARING_ZH.md`、`docs/LEARNING_R100_ZH.md`、`docs/LEARNING_EMBEDDINGS_E131_ZH.md`；中文Java/Python及研究解释按这些入口展开。日文资料在对应主题的JA文档，不能用无标签分数包装成发表准确率。

## 14. 本次交接工作的边界

本次仅只读核对并新增本文件；没有启动App、音频设备、AI推理、独立补核查、训练、安装、更新、模型/音源下载、打包、Git提交或上传，也没有删除任何文件。现有132阶段独立核查缺口及未提交文件如实记录，没有用旧112报告假装补齐。

新 Codex 的第一步应是：**向本人确认新电脑各类材料的保存位置与本次允许的安装/下载清单，然后在明确授权范围内完成迁移。不要恢复自动开发。**

