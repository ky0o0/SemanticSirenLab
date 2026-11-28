# Windows耳机与音乐共存：已知机制与待验证项

2026-11-28查阅官方资料。本项目优先3.5mm有线耳机及电脑麦克风。以下协议机制来自官方文档，不等于本机/ThinkPad/XM6已经实测。

Bluetooth Classic的A2DP用于较高质量播放，HFP用于双向通话。应用打开蓝牙免提麦克风可能使设备切换通话模式；HFP输入输出为单声道，不能把这种输出当作保留双耳空间信息的立体声。[Microsoft：Bluetooth Classic Audio](https://learn.microsoft.com/en-us/windows-hardware/drivers/bluetooth/bluetooth-classic-audio)、[音频格式能力](https://learn.microsoft.com/en-us/windows/win32/coreaudio/communications-audio-format-capabilities)。本项目选择电脑麦克风有助于避开“使用蓝牙耳机麦克风”这一触发条件，但仍须实测，不能保证其他通话软件不会切换模式。

LE Audio的能力不同，依赖电脑、Windows、驱动与耳机共同支持，不能仅凭“蓝牙版本号”断言可用。[Microsoft：LE Audio](https://learn.microsoft.com/en-us/windows-hardware/drivers/bluetooth/bluetooth-low-energy-audio)。没有给XM6或ThinkPad未测配置编造编解码器/毫秒延迟。

本程序通过Java Sound选取实际Mixer和PCM格式，并不直接控制Windows WASAPI独占/共享标记；不能仅根据Java API名称宣称已经验证与所有播放器共享。当前输出仅在本人启用时打开，不占用输出是静音无人值守阶段的默认行为。读取设备清单也不等于成功打开、播放或完成热插拔测试。

本人后续室内低音量验证：同一输出分别播放普通音乐与提取信号，记录播放器/设备/采样率/模式、音量与掉音；测试播放器先启动和App先启动两种顺序；更换44.1/48kHz内容、设备断连重连、睡眠恢复、蓝牙有无通话软件；保留故障日志。输出不支持当前格式时应明确报错并静音，而不是擅自改系统设置。实际声压、耳机延迟、音乐掩蔽和可听警告保留须本人测量。

无人值守期间不启动音乐、不打开麦克风或播放。CPU受控负载与文件模拟可检验软件调度余量，但不能替代以上声学兼容实验。
