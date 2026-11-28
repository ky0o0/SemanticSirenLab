> v0.5.1更新：精确分窗、显式文件尾上下文、EOF恢复和异步系统遥测已完成。15min 1873/1873为处理完整性；同步遥测造成时钟迟到，修复后仅完成30s验证，30min仍待执行。详见docs/DETECTION_EOF_TELEMETRY_V051.md及docs/DETECTION_PIPELINE_V051.md。新阶段包v0.5.1-window保留旧版；最新交付源/备份提交与SHA见同级DELIVERY_CHECK-v0.5.1-window.json。当前静音验证窗口供本人查看，正常使用请关闭它再StartDetection.cmd。

# SemanticSirenLab v0.5 检测与提示阶段报告

已有项目现可运行官方YAMNet警笛/汽车喇叭检测模式，支持本地文件和本人启动麦克风、可调阈值/提示/比例/恢复、独立提示、内置音乐PCM降至原基线50%并平滑恢复；Windows选中应用会话接口已实现，系统主音量不接入。默认静音，未保存私人mic录音，没有训练或修改模型。Semantic Hearing旧代码/39.pt/实验/阶段包完整保留，提取优化暂停。

## 可用入口和交付

- 本机：StartDetection.cmd（Start.cmd也默认检测）；原提取StartExtraction.cmd。
- 新机源码：DetectionSetup.cmd → CheckDetection.cmd → TestDetection.cmd → StartDetection.cmd。不复制venv，不依赖GPU，不为检测安装PyTorch/39.pt。
- 同级SemanticSirenLab-migration-v0.5-detection.zip：源码、锁定依赖、下载校验、安装启动测试、文档与非敏感研究数值；不含模型/音频/凭据/虚拟环境。
- 同级SemanticSirenLab-data-v0.5-detection.zip：真实CSV/图表/来源和方法。
- 同级SemanticSirenLab-portable-v0.5-detection目录和ZIP：原生EXE及Java运行时；FirstSetup准备检测环境，DetectionTest测试。未在ThinkPad从零安装，不把本机捆绑JRE+现有项目资产的验证冒充新机测试。
- GitHub既有私有仓库 https://github.com/ky0o0/SemanticSirenLab ，普通commit与既有脱敏备份谱系，不强推不公开。最终实际同步源/备份提交及各包SHA256见同级DELIVERY_CHECK-v0.5-detection.json。

## 真实验证

实际GUI操作验证导入、运行、警告、提示事件去重、PCM增益0.500及恢复1.000、停止/关闭、语言主题；无人值守played=0。最新UI微调又通过三语×深浅主题、aux环境真实导入及关闭回归。截图逐张确认无私人内容后放research/screenshots-v05。

58项Python回归、22项官方模型/文件/状态/PCM/释放自测通过；新原生EXE无声枚举和捆绑JRE模型检查通过。49项锁定依赖、8项官方资产、Java --release17/class61、24份PowerShell脚本通过。Windows实际闲置会话7项测试通过，包含50%写读、重复不叠乘、平滑恢复、心跳丢失恢复与退出；未验证Spotify/浏览器实播。

5来源组成41条件（36人工SNR混合），453个真实模型窗口。模型平均8.111ms、P99 9.431ms。1分钟123/123窗口、5分钟623/623窗口，均0跳过、0模型超预算；5分钟均值8.739ms/P99 11.430ms/最大14.319ms、软件窗口均值10.770ms、RTF约0.01815，Python RSS首尾约414MiB。此为当前Ryzen5600X后端结果，不是ThinkPad或完整App CPU评估，更不是声学告警延迟。

控制器初版读取阻塞导致18秒无输入未退出，修复后15秒退出；这是可确认的故障修复前后数据。不同模型/不同录音窗口的时延不称为优化前后对照。分数/CSV和失败条件完整保留，数据、3图、方法及局限见docs/DETECTION_RESULTS_V05.md。

## 已知限制与下一步

没有可靠独立事件标签，因此不报告检出率、误报率、漏报率或编造响应/置信度。短喇叭可能只有1个高分窗口，默认2窗口确认会遗漏；部分加噪警笛分数低。当前阈值是未校准工程初值，未为数据漂亮修改标准。

模型约975ms上下文、480ms步长和连续确认都会增加响应等待；约8ms仅模型前向。提示期间mic屏蔽并重收上下文会产生盲区，真实回声未测。麦克风/耳机/XM6/3.5mm/蓝牙、声压、Spotify/浏览器实际播放、ThinkPad、拔插/睡眠、真实声学延迟和人工听评均待本人室内低音量验证；没有自动开mic或播放。

后续每小时任务继续D57短喇叭/窗口对齐、D58更长检测与完整App长稳、标签协议和UI结果整合。1/5min有效数据不重复；旧提取长测按本人切换取消，完成与部分保留。自动调度仍受App/休眠/联网/额度影响，截止2026-12-02 13:11 JST。原型仅室内研究，不作为道路安全保障。
