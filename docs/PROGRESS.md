# 开发进度与交接记录

更新：2026-11-27。继续工作先读本文件、README与RESULTS，无需重复安装已存在依赖或重新扫描系统。

| 阶段 | 本轮完成 | 实测 / 未完成 | 下一步 |
|---|---|---|---|
| 1 环境 | 项目独立目录、Git、私有Python3.10.11+venv、CPUtorch1.13.1、最小推理依赖，复用Git/VSCode/WPILib JDK17 | 本机验证成功；JDK25未修改，未改全局环境和FRC。Miniconda/IDE扩展非运行必需，未装；不自动接受安装器许可证 | 新电脑用Setup，系统工具若缺失由本人决定许可/安装 |
| 2 模型 | 官方固定源码+39.pt+SHA256，原网络AST加载；普通立体声及单声道复制，真实日本录音/一般警笛/雨声验证 | CPU模型运行与流式对齐通过，输入输出和逐块数据保留；准确率未确立 | 独立日本实录、多背景、盲听标注 |
| 3 Java音频 | Java Sound设备枚举、44100Hz采集、单声道兼容、输出增益/限幅/静音、有限队列与积压停止 | 文件管线/PCM通过；检测无可用麦克风，实际采集/播放待测 | ThinkPad麦克风与有线输出验收 |
| 4 集成 | stdin/stdout二进制管道、本地CPU、一次加载、每会话及AI切换重置、超时销毁 | 真正Java→Python→Java文件流通过；未用预处理音频冒充 | 实际设备连续音频与断连测试 |
| 5 界面 | Swing输入输出、Start/Stop、AI、默认静音、音量、双波形、电平、性能/CPU/内存、CSV导出与延迟录音分析 | 桌面选择文件到推理结束已查看；播放相关按钮的硬件效果、导出文件对话框和延迟实际录音尚未逐一验收 | 实机室内操作验收 |
| 6 测试 | 真实单次线程比较、负对照、已知混合、120秒模型持续状态、5个Python测试、JavaIPC/文件测试 | 单线程省CPU但超时较多，保留2线程；混合实验SI-SDR仅+0.414dB；长时硬件和检出指标未测 | 不改变网络/权重，继续测调度和缓冲；人工标注 |
| 7 交付 | 中文README、来源许可、数据、锁定版本、构建/安装/启动/样本脚本、迁移说明 | JDK17与PowerShell5.1本机通过；新机一键安装待到货验证 | 按THINKPAD执行，不把桌面结果当ThinkPad结果 |

## 2026-11-28恢复说明

上表及后文为第一轮原始开发记录，保留历史语境。当前已实现Live/Test/Results、13项Python与Java生命周期回归、14段实录元数据、120混合/9负样本/15兼容实验，旧1/5/15/30/60分钟均已完成。默认现为832帧、2线程、子进程KMP_BLOCKTIME=0，原生decoder仍416帧。旧60分钟729次模拟队列超限明确判为未满足容量标准；低空转一小时复测进度保存在experiments/stability-passive-v3，不预填结果。最新根目录README、RESULTS、BENCHMARK、CHANGELOG和TODO优先。

GitHub私有备份已建立：https://github.com/ky0o0/SemanticSirenLab 。本地原始main历史保留，远程仅脱敏快照线性历史；详见GITHUB_BACKUP.md。恢复操作未开启实际麦克风或播放声音。

### 本轮结束状态

低空转一小时已完成，190,818块全部有序处理，模拟队列超限/丢请求/协议错误/崩溃均0，88个单块超预算；IPC均值8.644ms、P99 10.996ms、RTF0.458。最新15项Python回归和Java两段实录/生命周期/布局/退出通过。不存在仍在等待的文件长测；相关子进程已正常退出。完整数据、最终报告和迁移包在根目录文档与上级交付目录；硬件与人工研究事项继续按TODO、RESEARCH_PLAN执行。

## 架构与不变量（第一轮历史设置）

- Java17标准Swing+Java Sound，无Java第三方依赖；所有编译--release17。
- 官方Net参数由原config读出，label来自原dataset顺序，siren零基16；不可改权重、替换模型或训练。
- 44100Hz，每步窗口480×2 float，输出416×2；前后各32，三个官方状态跨块保留。不能每块调用无状态forward。
- Python子进程只加载一次；二进制IPC无网络；stderr到experiments/logs，stdout不可混入文字。
- 输出默认关闭，AI OFF静音，异常关闭播放，最大软件增益0.25，峰值限幅0.15；耳机ANC独立。
- 实时麦克风音频不保存；文件实验保存输入输出。性能CSV不含录音；声学E2E未实测时保持空。
- Python CPU/RSS在AI OFF时没有新采样，CSV记NaN，不能写0。JavaCPU累计纳秒、堆字节、增益/输出状态逐块记录；每会话另存properties元数据。

## 解决过的问题

- 主机PATH无java/python/conda：找到现成WPILib JDK17；Python用官方NuGet私有部署，不修改PATH，也不碰已有JDK25。
- 原requirements含训练/数据/房间模拟依赖：保留原源码，选择完整原定义执行，省去非推理工具；源码哈希和原forward对齐验证保证边界透明。
- 旧pip在PyTorch索引解析typing_extensions失败：固定pip24.3.1，在PyPI先装固定依赖，再从官方CPU索引安装torch --no-deps，已修复。
- 音频Port控制器不能当采集线路：设备筛选限定TargetDataLine/SourceDataLine，不把音量控制端口误报为麦克风。
- Windows运行时JAR被占用：启动仅在源码更新时重编译；开发重建前先关闭App，不反复覆盖运行中的JAR。
- 文件末尾不足32帧时仍在lookahead内：补一次零窗口处理尾音，并以文件预期帧数检查块数，避免被常规长度样本漏测。

最终5秒文件回归：531块（与预期完全一致），AI OFF15块，默认静音，IPC超预算1块；会话properties、增益/输出状态、JavaCPU累计时间、堆内存及AI OFF的NaN采样均已实际核对。官方仓库diff为空，39.pt哈希复核不变。

## 下次最有价值的工作

ThinkPad到货后，按THINKPAD和EXPERIMENT_PROTOCOL做静音采集→低音量有线播放→Stop/拔插/音乐共享→同步声学延迟→独立数据听评。当前无法完成的都依赖真实设备或人工标注；不存在需要改核心路线的已知阻塞。
