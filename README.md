> 2026-12-01 E130 r2：E130训练候选原片已核66/180，验证/测试未取、E131未训练。修正只因容量过小而拒绝合法96kHz/24bit原WAV的运输限制，原来源分组/原MD5/请求限流不变。[真实恢复证据](docs/NATIVE_AUDIO_LIMIT_E130_R2_ZH.md)。App e96d7681不变，GUI仍待复核。

> 2026-12-01 D132／E130：当前0.9.1-development+D132修复模型退出后不释放会话及重试操作丢失；本机JAR已更新、同一StartDetection入口，原模型/阈值不变。40组Java17/25数字故障检查通过，图形交互当前未能核验，未冒称GUI/硬件验收。[恢复说明](docs/MODEL_RECOVERY_D132_ZH.md)。E130已有47/180训练原片，验证/测试未取，E131未训练，继续按持久限流。

> 新研究进度：16个新来源原WAV校验与相位对照已完成；原默认YAMNet保留。迁移头代码已准备但数据受服务端限流，尚未真实训练。详[新音源实验](docs/US8K_PHASE_E129_ZH.md)、[迁移准备与恢复](docs/TRANSFER_DATA_E130_E131_ZH.md)、[入门学习](docs/LEARNING_EMBEDDINGS_E131_ZH.md)。App版本与现有启动方式不变。

> 当前0.9.1-development已修复实时读取跨提示门控后不再产生检测窗口的问题。[方法、真实对照及限制](docs/CAPTURE_RECOVERY_D111_ZH.md)。正常仍从StartDetection.cmd／现有桌面快捷方式启动；启动不打开麦克风或自动播放。

# SemanticSirenLab · 警笛与汽车喇叭研究

Windows桌面室内研究原型：官方YAMNet真实检测、提示音、固定／自适应音乐降音与五种听觉模拟。Java17兼容、CPU运行，不需要RTX。Semantic Hearing官方39.pt与旧研究保留，提取优化暂停。

## 直接使用

- 双击桌面 **SemanticSirenLab** 或项目 **StartDetection.cmd**，默认进入Live：手动选择麦克风与耳机，开始实时检测；文件预设／五模式位于Simulation。
- 默认环境为45秒城市人工混合，含4段喇叭；共14预设。默认音乐自动寻找已有alexgrohl-pop-music-478803.mp3，不下载，支持自定义。
- **开始完整模拟**先分析／生成，再播放；匹配保存结果可重放，明确无新AI。**生成结果音频**完成后不自动播放。音乐与环境同时结束。
- 正常默认允许低音量，启动不播放，Mute可选；模拟分贝不提高实际设备音量。实时麦克风需另在高级设置中手动开始。

Live／Simulation共用默认警笛0.20、喇叭0.20、确认1、音乐保留增益50%、恢复2秒，均可调整。模型分数不是概率，静态ANC／声级是未校准模拟，不是实测耳内读数。

[完整当前使用说明](docs/CURRENT_USAGE_ZH.md)解释文件模拟、缓存重放、手动实时输入、四页面与安装。播放保存分数不等于模型正在重新推理，模型几毫秒也不等于现场警告响应。

## 当前交付与资料

最新已核验冻结交付 **0.7.3**：源码、数据、原生三ZIP在项目父目录，详[交付说明](docs/DELIVERY_V073_ZH.md)和DELIVERY_CHECK-v0.7.3.json。之后源码文案更新不回写ZIP；同一桌面快捷方式始终指向现有源项目。

当前源码为 **0.9.0-development**，包含[D112后台模型预加载／复用](docs/MODEL_STARTUP_D112_ZH.md)、[D110实时音量双图](docs/LIVE_LEVELS_D110_ZH.md)、D107五页面及音乐控制、D105语言修正，尚未重新打包；旧0.7.3 ZIP保持原字节。

- [迁移与安装](MIGRATION.md)：新机重建Python／下载校验模型，音源包另行恢复，不复制venv或分发私人音乐。干净ThinkPad仍待本人验收。
- [真实结果](RESULTS.md)、[性能范围](BENCHMARK.md)、[来源许可](DATASET.md)、[先行研究](RESEARCH.md)、[开发状态](DEVELOPMENT_STATUS.md)、[任务队列](TASK_QUEUE.md)。
- [中文代码入门](docs/DETECTION_CODE_GUIDE_ZH.md)、[模拟学习](docs/LEARNING_HEARING_ZH.md)、[R100学生说明](docs/LEARNING_R100_ZH.md)。主要研究另有日文材料。
- [D103本地试听材料](docs/AUDITION_PREPARATION_D103_ZH.md)：6对12WAV、评分空白；音频／对应表仅本地，匿名不冒称盲法。
- [此前README完整历史](docs/README_HISTORY_THROUGH_V073.md)：旧默认静音、0.35／2、13预设与打包中说明均按当时版本理解；原成果未删除。

实体麦克风、XM6、蓝牙、有线、外部音乐实播、真实声压／声学延迟与人耳评价仍未验证。没有可靠标签或干净参考，不编造准确率、漏报／误报或纯净分离指标。本原型仅用于室内受控研究，不作为道路安全保障。

经审查的公开GitHub备份和同ID每小时恢复机制保留，截止2026-12-02 13:11 JST。实际执行受电脑状态、网络及额度影响；同步状态以BACKUP_STATUS.json为准。历史README与所有研究数据保留。

当前上传范围和第三方许可见[PUBLICATION](PUBLICATION.md)。EfficientAT对照与条件性微调按本人最新任务推进，原版YAMNet为保留对照，未自动更换默认。


## 新增研究（E113—E118）

当前App仍为0.9.0-development，使用原YAMNet。EfficientAT短窗异常与小型分类头未改善的结果均保留，未接入默认Live。[官方模型对照](docs/EFFICIENTAT_E113_ZH.md)、[分类头与失败分析](docs/TRAFFIC_HEAD_E115_ZH.md)、[新24录音来源](docs/DATASET_E118_ZH.md)、[中文学习说明](docs/LEARNING_RESEARCH_E113_ZH.md)、[日文研究资料](docs/EFFICIENTAT_E113_JA.md)。

可选研究环境通过SetupEfficientATStudy.cmd准备；不会更改App默认或打开设备。实验检查点／音源只本地；公开下载源码不包含权重及训练检查点。


新增研究：[新域／上下文E119](docs/NEW_DOMAIN_E119_ZH.md)、[MN10末端定位E120](docs/MN_LAYER_E120_ZH.md)、[上下文学习说明](docs/LEARNING_CONTEXT_E119_ZH.md)。只有研究代码／结果增加，App默认不变。
