# Semantic Siren Lab

Windows 11 / Java 17 + 本地 Python CPU 推理的室内研究原型。官方 Semantic Hearing `39.pt` 已实际加载，并完成真实录音、状态流式一致性和Java集成验证。**尚未验证真实麦克风→有线XM6的声学链路，也未证明可靠检出日本救护车。**

## 现在启动

双击项目根目录 **Start.cmd**。当前电脑已配置环境，无需重复安装。输出始终默认关闭。

1. 没有麦克风时，点“选择 WAV”，选 `experiments/japan-baseline-t2/original_channels/input.wav` 或 `samples/esc50-siren.wav`。
2. 点Start；界面显示真实逐块推理波形、耗时和资源使用。文件按实时节奏读取，不是播放预先提取的输出。
3. 初次只做静音分析。之后在室内确认耳机连接、音量最低，再显式勾选“开启低音量输出”。音量默认10%，上限25%，另有0.15数字峰值硬限幅。数字限幅不能保证不同耳机/系统音量下的实际声压。
4. “立即静音”关闭并清空播放线路；Stop停止整个会话。AI OFF为静音，不作原音直通；不控制耳机ANC。

当前检测没有可用音频采集设备，保留文件实验路径。若接入麦克风后点击“刷新设备”；输入优先44100Hz/16bit双通道，硬件不支持时尝试单通道并在界面说明复制限制；不支持44100Hz会清楚报错。不会硬编码设备名称。3.5mm耳机可能显示为系统扬声器/Realtek音频设备，不一定显示Sony名称。

## 已实现与已验证

| 功能 | 状态 |
|---|---|
| 官方checkpoint严格加载、siren标签、CPU推理 | 已实测；权重与网络未修改 |
| 416帧流式状态、32帧前看、与原forward对齐 | 已实测 |
| Java/Python本地二进制管道、单次加载、AI切换复位 | 已实测 |
| 文件逐块实时管线、默认静音、界面波形和数据更新 | 已实测 |
| Java17编译与运行 | 已在Temurin17.0.16运行；class major61 |
| 麦克风采集、设备选择、播放、音量、立即静音、错误关闭 | 已编写；物理音频链路待设备实测 |
| CSV日志、CPU/RSS监测、输入输出软件队列估计 | 文件模式已产生真实数据；有声缓冲行为待测 |
| 声学端到端录音分析 | 分析工具与已知移位测试完成；实际声学测量未完成 |
| 日本警笛检出率/误报率/多场景分离效果 | 待独立数据与听评；提供标注统计脚本 |
| 120秒模型有状态运行 | 已测；不是整机长时或真实麦克风稳定性验证 |

真实数据和限制见 [实验报告](docs/RESULTS.md)、[进度记录](docs/PROGRESS.md)。

## 环境与迁移

本机复用现有Git、VS Code和WPILib自带JDK17；未改FRC文件、JDK25或全局环境变量。独立Python来自官方CPython NuGet3.10.11，放在`.runtime`，依赖放在`.venv`。只安装PyTorch1.13.1+cpu、NumPy、SciPy、SoundFile、psutil等推理依赖；未安装Anaconda、Miniconda、TensorFlow、CUDA或训练数据/训练工具。VS Code扩展包非运行必需，本轮未安装，也未自动接受其第三方许可证。

在另一台电脑双击 **Setup.cmd**，然后 **Start.cmd**。需要可用Git、JDK17或更新JDK和联网下载依赖；完整步骤见 [ThinkPad迁移](docs/THINKPAD.md)。脚本只在项目内配置，不提升管理员权限；缺少需要安装的软件时给出明确错误，不自动接受系统安装器许可证。

如果JDK不在标准位置，可仅在当前PowerShell会话设置：

```powershell
$env:LAB_JAVA_HOME = '你的JDK目录'
.\scripts\start.ps1
```

所有Java编译统一 `javac --release 17`；Swing和Java Sound使用JDK标准库。启动脚本仅在源码比JAR新时重建；修改源码后应先关闭正在运行的App，避免Windows锁定JAR。

## 文件结构

```text
java/src/lab/        界面、Java Sound音频、子进程IPC、无硬件集成测试
backend/            原版网络加载、流式worker、文件验证、延迟/标注分析
scripts/            环境安装、构建、启动、测试、示例下载
vendor/             上游仓库、SpeechBrain原文件、许可证、固定版本和SHA256
samples/            带署名的公开实录测试素材；SOURCES.md说明许可和局限
experiments/        实际输入/输出、逐块CSV、JSON；sessions为App性能日志
docs/               事实来源、实验结果、迁移、方法、开发进度
tests/              状态对齐、坏输入、延迟分析的实质测试
.runtime/ .venv/    本机私有运行时，不直接迁移虚拟环境
build/              --release17 编译产物
```

## 研究边界

原始神经网络、权重、20类定义与声音提取技术属于Semantic Hearing作者。本项目新增Java桌面、Java Sound采集播放、本地IPC、安全输出控制、轻量原码加载和实验记录工具。模型只按`siren`类别提取，不区分日本救护车/其他警笛，也不是声音存在性分类器。单声道复制与普通立体声都不能冒充耳位双耳录音。

实时麦克风音频只在内存和子进程管道中流转，不上传，也不长期保存；CSV是性能数据。离线验证会保存所选公开录音的输入和输出，方便重现实验。Windows共享混音通过标准Java Sound设备进行，不主动使用独占API；与音乐应用共存仍须在实际声卡/耳机上测试。

上游署名、依赖边界、模型许可证信息见 [技术来源](docs/TECHNICAL_SOURCES.md) 和 [第三方声明](THIRD_PARTY_NOTICES.md)。
