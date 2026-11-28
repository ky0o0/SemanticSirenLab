# SemanticSirenLab

> v0.3安装路径：本机原生Java启动器在中文目录会报java.dll缺失（17/25均复现）。请使用可写ASCII目录；空格路径及中文音频的GUI导入/真实AI已通过。未修改系统区域设置。

Windows11室内研究软件：Java17兼容桌面、Python/PyTorch CPU、Semantic Hearing官方39.pt；另提供独立YAMNet铃声识别。保留原模型、权重和网络，不训练AI，不需要RTX/CUDA。**汽车喇叭在部分实录中被严重削弱；铃声仅识别，未实现分离；本原型不保障道路安全。**

开发、实验与交付状态见[DEVELOPMENT_STATUS.md](DEVELOPMENT_STATUS.md)和[TASK_QUEUE.md](TASK_QUEUE.md)。旧有效基线及原始数据保留。最新完成报告以FINAL_REPORT注明的版本和时间为准；长测执行中不提前填结果。

## 安装与启动

在Windows x64解压源码，运行`Setup.cmd`，再运行`Check.cmd`、`ModelTest.cmd`、`Start.cmd`。Setup在项目内取得固定版本Python3.10、CPU依赖、官方源码和39.pt，校验下载，取得项目内Temurin25并以`--release 17`编译。不会修改全局PATH/JAVA_HOME、FRC或系统安全设置。启动不需要GitHub账号。

自行车铃模块另运行`AuxSetup.cmd`。它创建独立TensorFlow CPU环境，避免改变核心PyTorch依赖；`AuxTest.cmd`执行真实辅助模块/故障/恢复测试。首次安装需要网络和磁盘空间；源码包不含模型、录音、凭据或虚拟环境。

原生便携版内置Java运行时，可运行`FirstSetup.cmd`在新电脑重建Python与模型，再双击`SemanticSirenLab.exe`。它不是离线免安装AI包；不复制开发机venv。源构建入口是`BuildPortable.cmd`。完整说明见[MIGRATION.md](MIGRATION.md)。

## 四个页面

| 页面 | 实际功能 |
|---|---|
| Live | 用户明确启动的麦克风或WAV模拟；目标开关、联合/独立提取、异步铃识别、AI开关、设备、静音/限幅、真实同步波形、频谱/瀑布、计时/CPU/内存及异常 |
| Test | 导入文件、拖选/输入时间区间、官方AI、真实分量/频谱比较、按需试听、保存WAV/CSV/PNG、所选模块60秒静音测速、同步声学录音候选延迟分析 |
| Experiment | 从许可源或自选文件构建实验；背景、SNR、声道、模拟采样率、运行档、幅度、区间、种子、重复次数；可编辑/保存/加载JSON和运行批量矩阵 |
| Results | 读取真实保存记录，显示目标/策略/档位/来源划分、性能及适用的录音轨指标；筛选、排序、CSV/图表导出。空白表示未测 |

联合策略只产生联合提取音频；独立策略才产生各类别真实分量，并逐样本相加。单独选择铃声时，没有提取结果音频。YAMNet原始分数不是概率或已验证准确率，首个完整窗口需约975ms。AI OFF只关闭本软件处理和输出，不控制XM6的ANC。

支持中文、日文、英文控件和深浅色主题。首次使用显示教程，设置保存在项目`.runtime`，声音输出状态不会持久恢复。原始模型日志、协议名和部分专业计时文本保留原文。

## 使用边界

默认关闭声音输出。顶部立即静音始终可用；Stop、AI OFF、换目标及异常都会关闭输出。默认增益10%、最大25%，数字峰值限幅0.15；数字限幅不代表已测声压。无人值守任务全部使用录音文件、无声卡输出，不采集或上传私人环境录音。

当前电脑没有可用麦克风。ThinkPad X14内置麦克风、XM6的3.5mm/ANC、设备拔插、共享音乐、声压和真实声学端到端延迟需本人室内验证。普通立体声和单声道复制都不是真正耳位双耳。

## 已有实测证据

- 49段真实公开录音、48个原始来源分组，记录逐条许可和SHA256；没有把人工混合或程序音当成实录。
- 完成726条件矩阵：714个输入/目标/策略组合、678个输入样本哈希，使用18个实录源分组。432个SNR条件、36对同输入联合/独立、短事件、模拟声学和输入兼容对照。数字不是独立录音数。
- 36对中独立提取的录音轨SI-SDRi平均比联合高4.989dB，但需要两次推理。部分喇叭录音严重衰减，高SNR警笛的录音轨改善量为负；有原始背景的参考不能当纯净警笛真值。
- 完成21组新模块/档位30秒静音对照。双目标独立+铃在416/832帧出现积压；1664帧/1线程RTF0.655，30秒无模拟队列超限，仍有1个超预算块。Low Power是资源档名称，功耗和省电效果未测。
- 原版1/5/15/30/60分钟和低空转60分钟结果保留。后者190818块、IPC均值8.644ms/P99 10.996ms、88次单块超预算，无模拟队列超限/丢请求/崩溃。新增模块长测另行保存，不冒充已完成或真实声卡验收。

详见[RESULTS.md](RESULTS.md)、[BENCHMARK.md](BENCHMARK.md)、[扩展分析](docs/EXPANDED_RESULTS.md)。检出率、误报率、MOS、纯净自然目标分离指标及声学端到端数据缺证据时留空。标签工具和协议见[人工标签方案](docs/LABEL_PROTOCOL.md)。

## 其他入口

| 命令 | 用途 |
|---|---|
| Test.cmd | 模型/数值/多目标/异常/资源/布局回归；存在辅助环境时加真实YAMNet测试 |
| Benchmark.cmd | 基础文件流性能；`-Long -Include60`选择长测试，全部静音 |
| Research.cmd | 原版120条件等历史研究方案的新目录复现；不会覆盖已有有效结果 |
| ResumeMatrix.cmd experiments/中断目录 | 只继续未完成case到新目录，保留旧数据与代码版本；全726已完成时不重新加载模型 |
| Update.cmd | 只对正确私有仓库的干净main做fast-forward；拒绝覆盖本地修改/分叉历史 |
| scripts/dataset.ps1 | 按49条固定清单恢复公开音频并核验SHA；不把清单重建成早期14条 |

配置文件实验最多10分钟源文件、60秒选段、20次重复；重复仅是性能复测，不是新增独立样本。GUI普通文件任务有20分钟总时限，批量45分钟计算预算另有50分钟任务上限，均可取消。Live请求与模型启动有独立看门狗。当前可执行完整命令参数见脚本及TASK_SPEC。

## 资料与版本

[架构](ARCHITECTURE.md) · [数据与许可](DATASET.md) · [先行研究与页码](RESEARCH.md) · [ThinkPad迁移](MIGRATION.md) · [中文Java学习](docs/JAVA_LEARNING_ZH.md) · [日文发表参考](docs/PRESENTATION_JA.md) · [变更](CHANGELOG.md) · [待验证](TODO.md)。发表图在research/figures，汇总与脱敏逐例数据在research/tables、research/data；本机原始音频和数值在samples、experiments。

唯一授权备份为[GitHub私有仓库](https://github.com/ky0o0/SemanticSirenLab)。本地开发历史与远端脱敏快照历史分别保留，普通推送，无强推/公开/历史删除；见[GITHUB_BACKUP.md](GITHUB_BACKUP.md)。小时自动恢复曾实际运行并按租约恢复，当前可执行工作完成后已通过应用API删除停止；没有下一次触发。恢复记录保留，设备/标签后续由本人发起。
