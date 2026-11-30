# 历史README完整保留（D105整理前）

下面保留截至0.7.3交付时的README原文；其中旧默认静音、0.35／2窗口、13预设及“打包中”等表述属于当时阶段，不代表当前行为。当前入口与使用方式请以项目根README.md为准。原文相对链接按原项目根目录解释，未改写历史实验内容。

---

> **最新已核验交付：0.7.3**。源码／数据／原生三包在项目父目录，详[交付说明](docs/DELIVERY_V073_ZH.md)和DELIVERY_CHECK-v0.7.3.json；当前桌面快捷方式仍启动现有源项目，旧包保留。新data已含当前研究方法与协议，3研究9份数值从实际ZIP独立复现。

> 0.7.3合并交付候选正在生成，[说明](docs/DELIVERY_V073_ZH.md)。是否通过以父目录DELIVERY_CHECK-v0.7.3.json为准；旧0.7.2-r1包保留。当前源码／同一桌面入口不变。

> [D103本地试听材料说明](docs/AUDITION_PREPARATION_D103_ZH.md)：6对12WAV已数字生成并核验，未试听、未评分；含音乐与许可限制的音频／对应表仅本地。正在进行0.7.3合并交付，旧包保留。

> Results研究报告现在可直接阅读排版后的标题、段落和数据表，保留JSON／CSV／真实图表；新增R101。[使用与验证](docs/READABLE_RESEARCH_D102_ZH.md)。

> [R101边界敏感性](docs/BOUNDARY_SENSITIVITY_R101_ZH.md)／[日文](docs/BOUNDARY_SENSITIVITY_R101_JA.md)：实际对照不支持所测边界假设能解释京都完整点的骤降，保留原失败与默认。

> 新研究[R100控制窗口／斜坡消融](docs/CAUSAL_ABLATION_R100_ZH.md)、[日文](docs/CAUSAL_ABLATION_R100_JA.md)、[初学者说明](docs/LEARNING_R100_ZH.md)已加入Results；保留失败和边界不确定性，生产默认不变。

> `ReproduceJapaneseControls.cmd`可在已有检测Python中只读复现R98数值，不需JDK／Matplotlib／模型／原始录音，明确本次推理0；本机39行／3CSV及完整JSON均已复现。

> 新增开发测试入口：先完成检测环境后，`PrepareDeveloperTests.cmd`只补缺失的项目Java工具，`DeveloperChecks.cmd`合并准备／完整性／虚拟桥检查，默认不推理、不发声、不启mic。当前已有工具复用、实际安装0；[说明与验证边界](docs/DEVELOPER_TESTS_D99_ZH.md)。

> 最新研究R98：新增两条已许可日本录音，65真实音频窗；连同R95为3源36控制条件，保留超出与无标签限制。[中文方法／结果](docs/JAPAN_ADAPTIVE_R98_ZH.md)、[日文资料](docs/JAPAN_ADAPTIVE_R98_JA.md)、[初学者说明](docs/LEARNING_R98_ZH.md)。Results新增只读条目及真实图。当前开发0.7.3不重打包，v072r1正式迁移包保持。

> v0.7.2-r1三包已通过CRC／隐私、5041源码对应和原生首启，完整SHA见父目录DELIVERY_CHECK-v0.7.2.json。日常继续同一个桌面快捷方式；[交付说明](docs/DELIVERY_V072_ZH.md)。

> 当前v0.7.2源码已冻结：跨启动复用、会话桥退出保护及R94/R95研究合并。包的最终验证以父目录DELIVERY_CHECK-v0.7.2.json为准。见[交付说明](docs/DELIVERY_V072_ZH.md)、[保存结果复用](docs/SAVED_RESULT_REUSE_D96_ZH.md)、[会话桥说明](docs/SESSION_BRIDGE_D97_ZH.md)。

> 新增：重启后可安全复用身份一致的保存结果，明确无新AI。见[中文说明](docs/SAVED_RESULT_REUSE_D96_ZH.md)。旧结果保持先前状态，点击才播放。

> 最新D92：Live可选自适应音乐降音，独立隐藏红色触发线或警告阴影。方法、实际结果和边界见[自适应说明](docs/ADAPTIVE_D92_ZH.md)。正常桌面快捷方式仍启动当前StartDetection.cmd，v070历史包保留。

# 当前 v0.7：五种听觉模拟、同步双图与警告检测

正常启动默认允许低音量播放，**启动不自动播放**。点击播放或开始完整模拟后才出声；可勾选“静音”，麦克风仍需本人手动开启。新默认警笛／喇叭阈值均0.20、连续确认1窗口，手动参数保留。完整模拟以环境音长度为准，45秒环境对应45秒音乐与五种WAV。

Live右侧为可拖分隔的模拟声级和完整YAMNet分数双图，时间／游标／警告／拖动定位同步。当前14预设包含新默认城市人工混合，旧13源与本地alexgrohl音乐保留。Results研究浏览器提供新0.20／1结果与保留0.35／2基线，全部数据来自真实推理或数字计算，未做声学校准。

本机运行 **StartDetection.cmd** 或原桌面快捷方式。[使用／研究方法](docs/HEARING_SIMULATION_V070_ZH.md)、[默认参数与验证](docs/DEFAULTS_D90.md)、[可选静音说明](docs/OUTPUT_MUTE_D88.md)、[中文代码学习](docs/LEARNING_HEARING_ZH.md)、[日文研究说明](docs/RESEARCH_HEARING_JA.md)。当前数据见research/data/defaults-d90，原结果未覆盖。

以下版本条目为保留的历史说明；其中“默认静音／Test Mode强制静音／13预设／0.35与2窗”均按当时版本描述，当前行为以上文为准。

> Live新双图：上方听觉声级、下方完整YAMNet分数，可拖动分隔线和任意图进度，使用保存阈值与真实分数，未检测区间留空。见[验证说明](docs/DUAL_TIMELINE_D86.md)。

> 最新v0.6.2：13预设、桌面固定项目启动、保护式导出、完整新迁移/数据/原生包及单独本地音源包均已核验；[交付/使用说明](docs/DELIVERY_V062_ZH.md)。当前b274/Java17，默认静音，旧包保留。

> 桌面SemanticSirenLab快捷方式已创建，指向当前项目StartDetection.cmd，持续使用最新项目版本。移动/迁移后可运行CreateDesktopShortcut.cmd重建。

> 新增13种预设音源：打开即自动载入日本救护车与本地默认音乐，可直接完整模拟/生成结果，自定义导入保留。场景、真实验证及音源迁移见 [预设音源说明](docs/PRESETS_V062.md)。默认静音。

> 开发补丁D70：修复导入取消/重启和EDT交付竞态、补充迁移提示。`TestDetectionEdges.cmd`提供17项边界检查；可见GUI补充验证尚未通过，正式v060包仍保留888e。见 [D70说明](docs/DETECTION_EDGES_D70.md)。

> v0.6 操作体验更新：默认本地 alexgrohl 音乐、一键完整模拟、真实 AI 驱动 WAV 与三轨独立进度/导出；完整说明及验证范围见 [SIMULATION_V060](docs/SIMULATION_V060.md)。旧实验结论不变。

> 后续研究已保存：183人工条件/7686窗及等时间跨度研究、官方子类缓存审计均完成，正常类别不变；真实Keras/LiteRT进程退出恢复各6项通过。`ReproduceCachedResearch.cmd`无需模型/音频/私有矩阵逐行复现4575行；`TestBackendFailure.cmd`默认测试Keras，仅终止本测试自有分类器。新命令均使用开发租约，先关闭此项目其他App。详见docs/SHORT_HOP_V054.md、TARGET_TAXONOMY_V054.md、BACKEND_FAILURE_V054.md与CACHED_REPRODUCTION_V054.md。

> v0.5.4安全修复：输出失败会解除声音许可、停止检测并请求恢复音乐，即使Swing堵塞也先执行安全动作；修复PCM短写和资源释放异常。19音频代理+6 Swing+3输入清理检查、实际Java17文件模型/EOF及可见软件故障GUI通过；实体拔插/声学仍待验证。见[输出故障说明](docs/OUTPUT_SAFETY_V054.md)。

> v0.5.3阶段已完成：实际Java17静音四页GUI、文件检测/提示事件/音乐PCM50%与恢复、参数分数重放和CSV导出均验证。60min冻结核心7498/7498、0跳过，仍有2/180000输入点>20ms；新来源75片段/65组/750窗全521数值对照通过。默认Keras保留，可选 `SetupFloatLite.cmd → StartFloatLite.cmd`。最新实际数据与限制见[阶段结果](docs/DETECTION_RESULTS_V053.md)，四页截图及操作见[工作区说明](docs/WORKSPACE_V053.md)。旧39.pt与所有研究成果保留，开发继续。


> v0.5.2：30min核心3748/3748、0跳过；输入块仍有2次>20ms迟到。实际Java17/参数保存与状态切换/静音GUI重启验证通过。官方移动资产732窗出现127窗0.35决策变化，未替换桌面模型、无准确率。证据见[docs/DETECTION_RESULTS_V052.md](docs/DETECTION_RESULTS_V052.md)。全部旧结果保留。

> v0.5.1更新：精确分窗、显式文件尾上下文、EOF恢复和异步系统遥测已完成。15min 1873/1873为处理完整性；同步遥测造成时钟迟到，修复后仅完成30s验证，30min仍待执行。详见docs/DETECTION_EOF_TELEMETRY_V051.md及docs/DETECTION_PIPELINE_V051.md。新阶段包v0.5.1-window保留旧版；最新交付源/备份提交与SHA见同级DELIVERY_CHECK-v0.5.1-window.json。当前静音验证窗口供本人查看，正常使用请关闭它再StartDetection.cmd。

# SemanticSirenLab v0.6 · AI警告音检测与完整模拟

现有Windows项目已增加 **官方YAMNet警笛/汽车喇叭检测、独立提示、音乐50%降音及平滑恢复**。默认静音，Java17兼容，CPU运行。Semantic Hearing39.pt、旧四页App和全部研究结果保留，提取优化暂停；旧说明见docs/archive-v04。

## 启动

1. 本机直接双击 **StartDetection.cmd**（Start.cmd现在也进入检测界面）。
2. 新机解压到可写ASCII路径，执行 **DetectionSetup.cmd → CheckDetection.cmd → TestDetection.cmd → StartDetection.cmd**。检测安装不会下载39.pt或安装PyTorch，不复制虚拟环境，不要求RTX/CUDA。
3. 自动查找本机已下载的 alexgrohl 音乐（找不到可自定义导入），导入环境音后点击 **开始完整模拟**。点击 **生成结果音频** 可保存真实 AI 分数驱动的完整 WAV。三轨各自支持试听、暂停、进度和导出；默认静音，不打开播放设备。
4. **Results → 研究报告 / 图表 / CSV** 可查看四项既有真实研究。源码版可执行 `TestSimulation.cmd`（12+5+9检查）及 `TestTransportSoak.cmd`（默认300秒、合成输入静音压力），需要源码开发环境；自动检查已固定的Java17测试运行时。原生版一般检测不要求开发JDK。
5. 实际低音量试听由本人在室内操作，先选输出设备、调低音乐/提示滑条，再手动允许输出。麦克风另需本人点击并确认，不保存录音。无人值守不得开启这两项。
6. 外部应用列表仅控制本人选中的Windows音频会话，不碰系统主音量；必须先由本人让应用建立会话再刷新。**Spotify/浏览器实际播放尚未验证，内置播放器是当前回退。**

默认两阈值0.35、连续确认2窗口、结束保持1.5秒、提示冷却8秒、剩余音乐比例0.50、恢复2秒。这些是未校准初值。短促喇叭可能只过一次阈值，2窗口确认会漏掉；可在受控人工实验中改为1，仍需检验误报。模型分数不是概率，检测效果不作保证。

## 真实验证与数据

- 已通过实际GUI导入/开始/停止、生成音乐、警告、50%PCM增益、恢复、三语/深浅色及正常关闭流程。测试强制禁用实体麦克风和声音输出。截图见research/screenshots-v05。
- 22项静音检查、Windows真实闲置会话的50%写读/不叠乘/平滑恢复/心跳失联恢复测试，结果保存在research/detection-v05-*.json。
- 5个来源录音组成41条件（36人工SNR混合）/453窗口，真实YAMNet模型平均8.111ms、P99 9.431ms；**这不是声学警告响应时间**。无可靠事件标签，不报告检出率、误报率、漏报率。
- 持续运行测试、原始CSV、图表和最新结果以[检测结果](docs/DETECTION_RESULTS_V05.md)为准；不把旧提取成绩当作本轮检测成绩。

## 脚本与资料

- TestDetection.cmd：真实官方模型、文件、状态机、PCM及释放测试，始终静音。
- BenchmarkDetection.cmd：默认1分钟实时时钟流；PowerShell可用 `scripts/benchmark_detection.ps1 -Seconds 300 -File 本地WAV`，最长3600秒。
- `.venv-yamnet/Scripts/python.exe scripts/test_audio_sessions.py`：仅闲置会话的实际控制/恢复验证，不播放声音。
- `.venv-yamnet/Scripts/python.exe scripts/benchmark_detection.py`：固定已许可来源的41条件探索；已有数据不覆盖、不重复运行。
- [操作与限制](docs/DETECTION_MODE_V05.md) / [评价协议](docs/DETECTION_EVALUATION_V05.md) / [中文代码学习](docs/DETECTION_CODE_GUIDE_ZH.md) / [迁移](MIGRATION.md)。

旧声音提取通过StartExtraction.cmd打开，新机如需该功能再用原Setup.cmd。旧模型/数据/包不删除；YAMNet是分类器，Semantic Hearing是提取模型，两者不可混称。软件AI开关不会控制XM6 ANC。

每小时既有任务semanticsirenlab继续按最新TASK_SPEC和租约执行，截止2026-12-02 13:11 JST；实际调度受休眠、联网、App和额度影响。重要阶段普通commit后推送到既有GitHub私有仓库，不强推、不公开。未验证项目见TODO和TASK_QUEUE。

本原型仅供室内受控研究，不能作为道路交通安全保障。物理麦克风/耳机、声压、回声、ThinkPad、蓝牙、设备拔插睡眠和Spotify/浏览器实播均待本人验证。
