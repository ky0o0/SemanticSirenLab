# SemanticSirenLab 在 Android 上的可行性

**补充复算**　同一批 732 个录音窗在阈值 0.20 下，移动样例相对原版两类逻辑或翻转 75 窗。原图浮点导出在此批次为 0 窗。以下保留早期 0.35 的分析。二者均为桌面比较，不能直接推断手机表现。[方法与边界](REMEDIATION_ZH.md)

调研日期为 2026-12-11。范围为普通第三方 App、本机推理、手机本地播放音乐并向所选耳机提示。证据来自平台文档和项目以前保存的模型记录。本次没有 Android 真机测量。

| 项目目标 | 可行性判断 | 目前能支持的结论 |
|---|---|---|
| 用户开启后，切换到音乐 App 或锁屏时继续监听 | 有条件可行 | Android 明确支持用麦克风前台服务延续采集。用户停止、权限变化、输入竞争和厂商省电策略都可能中断有效监听。[麦克风前台服务](https://developer.android.com/develop/background-work/services/fgs/service-types#microphone) |
| 检测后提示，同时压低 Spotify | 可请求临时降音，不能保证结果或比例 | 系统可对符合条件的当前焦点持有者降音并恢复。普通 App 的音频焦点接口无法按包名把 Spotify 调至原增益的 50%，也无法指定它的恢复曲线。[音频焦点](https://developer.android.com/media/optimize/audio-focus) · [流音量的作用范围](https://developer.android.com/media/platform/output#volume-controls) |
| 手机本地运行 YAMNet | 有官方 Android 实现和手机基准 | Google 公布 Pixel 6 CPU 上的任务管线平均耗时为 12.29 ms。项目使用的同 HDF5 浮点图在目标手机上的耗时、内存及长时间稳定性均未知。[官方模型与基准](https://ai.google.dev/edge/mediapipe/solutions/audio/audio_classifier#task_benchmarks) |

## 1. 后台监听的启动边界

1. **启动顺序。** 用户在可见页面手动点开始，授予运行时权限 `RECORD_AUDIO`，再启动服务并及时提升为前台服务，提交前台通知。清单声明 `FOREGROUND_SERVICE` 和服务类型 `microphone`；对于 target SDK 34 及以上还须声明类型权限 `FOREGROUND_SERVICE_MICROPHONE`。通知宜显示监听状态和停止入口。Android 13 起即使用户拒绝 `POST_NOTIFICATIONS`，启动前台服务仍需提供通知；此时系统在活动应用任务管理器显示提示，常规通知栏可能看不到它。[类型与权限](https://developer.android.com/develop/background-work/services/fgs/service-types#microphone) · [启动步骤](https://developer.android.com/develop/background-work/services/fgs/launch) · [通知权限](https://developer.android.com/develop/ui/compose/notifications/notification-permission)
2. **切到后台与从后台新启动有不同条件。** 已在前台合法启动的麦克风服务可继续采集。Android 12 起对 target 31+ 的后台新启前台服务有一般性限制；麦克风权限另受“使用期间”限制。Android 14 上对 target 34+，未满足该权限条件时可在创建服务时抛出 `SecurityException`。普通开机广播、后台定时器或进程重启不能作为本项目可靠的自动开麦入口。平台列出的特殊豁免不能假定适用于本项目。[后台启动与使用期间权限](https://developer.android.com/develop/background-work/services/fgs/restrictions-bg-start) · [麦克风及开机限制](https://developer.android.com/develop/background-work/services/fgs/service-types#microphone)
3. **进程在运行并不证明采到了环境声。** Android 的输入竞争规则可能使采集方收到静音，来电、语音助手、另一个录音 App 或输入设备切换都应记录。支持全局麦克风开关的设备还可能因用户关闭麦克风而返回静音。Android 13 起，用户可在任务管理器停止整个前台服务应用。长时间低电平本身无法区分安静环境与系统静音，应结合录音配置和设备状态判断。[输入共享与静音](https://developer.android.com/media/platform/sharing-audio-input) · [麦克风隐私开关](https://developer.android.com/about/versions/12/behavior-changes-all#mic-camera-toggles) · [用户停止前台应用](https://developer.android.com/develop/background-work/services/fgs/handle-user-stopping)
4. **省电策略。** 熄屏、未充电、静置达到条件后，Doze 会限制网络并推迟作业、同步和普通闹钟。本地识别可避免依赖网络；不能用定时作业保证每 480 ms 取得一个窗口。用户选择“限制后台活动”时，具体限制还取决于厂商，可能影响前台服务的启动或持续状态。不能据规则推算某手机一定能锁屏监听几小时，或每小时耗电多少。[Doze 与 App Standby](https://developer.android.com/training/monitoring-device-state/doze-standby) · [系统与厂商后台限制](https://developer.android.com/develop/background-work/background-tasks/bg-work-restrictions)

## 2. 第三方音乐与独立提示音

**可实现的交互**是仅在即将播放独立提示音时请求 `AUDIOFOCUS_GAIN_TRANSIENT_MAY_DUCK`，取得焦点后播放，提示结束时调用 `abandonAudioFocusRequest()`。连续检测合并为一次提示可减少重复请求。单纯监听麦克风期间无需为了未来的提示长期占用播放焦点。target 35+ 的应用在 Android 15 及以后只有处于顶层或运行前台服务时才有资格请求音频焦点；失败时不能把界面记为“音乐已降低”。即使返回 `AUDIOFOCUS_REQUEST_GRANTED`，也只能确认焦点请求获准。[AudioFocusRequest 契约](https://developer.android.com/reference/android/media/AudioFocusRequest) · [音频焦点请求与释放](https://developer.android.com/media/optimize/audio-focus)

| 当前播放情形 | 在 Android 上能预期什么 |
|---|---|
| Android 8.0+，Spotify 在本机播放音乐、持有焦点、未声明语音内容或选择遇降音时暂停 | 满足官方条件时，系统自动压低原播放方的活动播放器，释放临时焦点后解除降音。请求者不能指定播放器包名、降音比例、恢复时长，也没有回执证明耳机实际声级变化多少。[自动降音的完整条件](https://developer.android.com/media/optimize/audio-focus#automatic-ducking) |
| 播客等语音内容，以及其他不满足自动降音条件的播放情形 | 当播放器将播客等内容声明为 `AudioAttributes.CONTENT_TYPE_SPEECH` 时，Android **不会自动压低该语音内容的音量**。这是系统的已知限制。播放器是否自行暂停，由其音频焦点处理逻辑决定。播放方选择遇降音时暂停、未持有焦点或系统早于 Android 8.0 时，同样不满足系统自动降音条件。[语音及暂停行为](https://developer.android.com/reference/android/media/AudioFocusRequest) |
| 要求“只调某个 App、精确保留 50% 并自定义平滑恢复” | 普通公开音频焦点 API 做不到 Windows 式的独立会话增益控制。改媒体流音量会影响同流的其他 App，不符合项目要求。精确比例只能作为本 App 自己播放音乐时的播放器增益要求，第三方音乐界面只能显示请求状态。[系统流音量](https://developer.android.com/media/platform/output) · [自有播放器音量接口](https://developer.android.com/reference/android/media/AudioTrack#setVolume(float)) |

## 3. YAMNet 格式、单窗速度与内存

**两个候选文件须分别讨论。** LiteRT 是运行时，`.tflite` 是模型文件格式。相同的模型家族名称和 float32 输入输出无法证明内部权重或分数一致。Google 的 Android 音频分类示例支持音频片段和流式输入。项目目标分数为 Horn 通道 302、Siren 通道 390。[Android Audio Classifier 指南](https://ai.google.dev/edge/mediapipe/solutions/audio/audio_classifier/android) · [TensorFlow 官方 YAMNet 源码说明](https://github.com/tensorflow/models/tree/master/research/audioset/yamnet) · [项目原版模型登记](../vendor/yamnet-manifest.json)

| 候选文件与来源 | 已有证据 | 对项目的含义 |
|---|---|---|
| Google 移动样例指定的 YAMNet，项目登记的模型修订为 `fcd63e19…`，SHA-256 前缀 `4d8b4a53` | 本机已有文件 4,126,810 字节。输入为 16 kHz 单声道、15,600 个 float32 采样，输出 521 个分数。官方任务表写 float32，样例所链接的具体模型卡及项目 FlatBuffer 检查显示该文件内部存有 INT8 权重。 | 既有桌面比较中，同一批 732 个窗口对 Keras 最大绝对分数差为 0.968214；在当时的 **0.35** 判定条件下有 127 窗改变。不能据此推算默认 0.20 的差异或称该文件比原版准确。[Google 样例模型选择](https://github.com/google-ai-edge/mediapipe-samples/blob/main/examples/audio_classifier/android/app/download_model.gradle.kts) · [样例链接的模型卡](https://huggingface.co/litert-community/MediaPipe-AudioClassifier-YAMNet) · [项目模型指纹](../config/mobile-yamnet.json) · [732 窗结果](../research/data/mobile-yamnet-v052/summary.json) |
| 项目从官方 HDF5 原始图导出的浮点 LiteRT 文件，SHA-256 前缀 `bb233646` | 本机已有文件 15,008,960 字节。未额外量化，原始图及三项输出保留。桌面既有 732 个录音窗和 7 个数学输入的比较提供了有限范围内的数值一致性证据。 | 更适合回答“能否复现当前 App 的判定”。在手机上仍须检查算子、输出映射及数值容差，不能假定能直接替换官方示例要求元数据的单输出任务模型。[浮点图的确切 SHA](../research/data/float-original-graph-setup-v053/provenance.json) · [项目转换与失败记录](ORIGINAL_FLOAT_V053.md) · [官方任务模型要求](https://ai.google.dev/edge/mediapipe/solutions/audio/audio_classifier/android) |

**手机耗时有一个可引用的量级。** Google 的 Audio Classifier 基准给出 Pixel 6 CPU 上 YAMNet **整条分类任务管线平均 12.29 ms**，即该配置约十毫秒级。该页没有为此行给出项目模型的字节哈希、P95、P99、冷启动或峰值内存，不能把这个平均数当作本项目浮点图的保证。按本项目默认完整首窗，15,600 ÷ 16,000 = **975 ms**；连续窗间隔 **480 ms**。前者是从空缓冲凑齐上下文的时间，后者是持续处理的到达间隔。已运行时的警告等待还取决于声音相对窗口的位置、是否越阈值、队列、音频焦点和耳机输出延迟，不能写成“12.29 ms 后用户听到警告”。[Google 模型表及 Pixel 6 基准](https://ai.google.dev/edge/mediapipe/solutions/audio/audio_classifier#task_benchmarks) · [项目窗口判定方法](../research/protocols/review-comparison-dec11.json)

**目标手机的进程内存暂无可信数值。** 单个 float32 输入缓冲为 15,600 × 4 = **62,400 字节**。模型文件大小与缓冲大小可核对；运行时还会使用张量工作区、运行库、音频缓冲和应用进程内存。模型文件映射、线程和委托配置也会影响观测值，不能把 4.13 MB 或 15.01 MB 当成整机运行内存。后续应分别记录空载、模型加载后、热运行和峰值，注明测量口径，例如进程 PSS。[LiteRT 基准测量项目](https://ai.google.dev/edge/litert/models/measurement) · [Android PSS 定义](https://developer.android.com/tools/dumpsys#meminfo)

**量化没有被证实是必需条件。** LiteRT 支持浮点模型；目标手机能否用本项目浮点图满足 480 ms 持续处理节奏、功耗和内存要求，要靠该机实测。只有届时确有瓶颈，才有依据比较量化前后的速度、内存和同窗分类分数。样例文件与 Keras 的已有差异不能单独归因为量化。[Google 训练后量化说明](https://ai.google.dev/edge/litert/performance/post_training_quantization) · [项目模型对照](ORIGINAL_FLOAT_V053.md)

## 4. 仍需真机确认的三组问题

以下是验收所需的观察项，本次仅查阅资料，未执行。每次需记录手机型号、Android 版本、target SDK、App 或模型版本、音频路由及电池设置，以便判断结果适用范围。

| 问题 | 真机应如何区分现象 | 当前边界与依据 |
|---|---|---|
| 监听是否连续、能维持多久 | 用户手动开始，依次观察桌面、切换播放器、锁屏静置、正常/省电/受限模式、来电或其他应用占麦、手动停止。分别记已读帧数、丢窗、系统静音标志、实际输入设备、最长断流、耗电及温度。 | 单凭服务通知或进程存活无法证明有效采集；一个厂商一次通过也不能推广到所有手机。[输入共享](https://developer.android.com/media/platform/sharing-audio-input) · [厂商限制](https://developer.android.com/develop/background-work/background-tasks/bg-work-restrictions) |
| Spotify 或浏览器能否降音并恢复 | 在受控低音量下分开测本机音乐、播客、浏览器；记录焦点请求结果、外部播放器继续/暂停、是否实际降音、恢复、耳机路由和提示音是否回灌麦克风。有线、蓝牙和远端播放分别标注。若要报告具体降幅或恢复时间，需可重复的输出测量。 | 没有本项目真机证据可承诺 Spotify 音乐必降、必恢复到指定曲线或降低 50%。[系统自动降音条件](https://developer.android.com/media/optimize/audio-focus#automatic-ducking) |
| 哪个模型能实时运行并保持判定 | 先用同一批授权文件，在相同 PCM 窗上比较目标手机与桌面两类分数和 0.20 越线结果。分别记模型 SHA、运行时版本、CPU 线程/委托、冷启动、首窗、热态 P50/P95/P99、积压、峰值 PSS；持续运行后再看热降频和耗电。端到端声学延迟另测。 | 官方 12.29 ms 只提供单设备参考。手机型号和运行配置未指定，当前没有本项目手机实测的耗时分布、RAM 上限或续航结论。[官方任务基准](https://ai.google.dev/edge/mediapipe/solutions/audio/audio_classifier#task_benchmarks) · [LiteRT 测量口径](https://ai.google.dev/edge/litert/models/measurement) |
