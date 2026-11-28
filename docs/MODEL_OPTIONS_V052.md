# CPU 与 Android 检测模型路线调查

核查日期：2026-11-28。本人最新授权允许调查其他模型；这份调查没有替换桌面YAMNet，也没有恢复39.pt优化或训练模型。

## 为什么先比较移动 YAMNet

目前短汽车喇叭案例在已有Keras模型上低于工程阈值。先分清运行后端差异与模型识别能力，才有意义选择新模型。Google AI Edge官方Android样例给出了移动YAMNet下载地址和SHA256；本项目固定到模型仓库revision，不使用随时间变化的latest。4,126,810字节的候选已下载并与官方样例公布的摘要一致，放在被忽略的`.runtime/research-models`，不上传模型。[官方样例下载脚本](https://github.com/google-ai-edge/mediapipe-samples/blob/main/examples/audio_classifier/android/app/download_model.gradle.kts)、[固定模型卡](https://huggingface.co/litert-community/MediaPipe-AudioClassifier-YAMNet/blob/fcd63e19bd0a7a0d3d8c9c070af1898f7dd29675/README.md)。模型卡API声明Apache-2.0；声明与SHA来源保存于config/mobile-yamnet.json，不等同签名认证。

官方TensorFlow仓库有单独的TFLite兼容导出路径，使用`tflite_compatible=True`。因此，同样名为YAMNet不足以证明每个浮点输出一致。当前候选是已经发布的float32模型，不是本项目重新训练或量化的模型。[官方export.py第125–163行](https://github.com/tensorflow/models/blob/c14bf9ad91962cf189f9f58db2132c06247fcd53/research/audioset/yamnet/export.py#L125)。

`scripts/compare_mobile_yamnet.py`在首次候选推理前写入协议：使用已登记且哈希匹配的全部来源（排除已停止的自行车铃分支），共享完全相同的15600个float32输入，先核对521类全部标签顺序。比较全部521分数的最大绝对误差，预先固定容差1e-4，并额外记录两类0.35窗口判定是否变化。交替运行顺序、各预热5次，保存逐窗结果和输入PCM摘要。尾窗补零单独标明，窗口数不能当独立录音数。

这项实验只判断数值/运行后端差异。它不是准确率检验，不会证明误报率低、短喇叭可靠或可作为道路安全保障。计时包含各自本地输入输出包装及复制，不是实际声学响应；同一进程里加载两个模型，不能据此宣称移动运行时节省多少独立进程内存。声音不播放，桌面默认后端不切换。长稳结束前不并行执行候选AI实验，避免污染负载。

## 核查纠正：float32 I/O 不等于全浮点权重

首次推理前进一步直接解析固定文件的FlatBuffer（没有导入TensorFlow、执行图或改模型），发现61个INT8张量，独立INT8常量缓冲共3,718,016字节，89个张量带量化scale；输入15600和输出1×521仍为float32。因此前文“float32模型”应准确理解为官方样例的float32输入输出接口，**不能当作全float32权重或与HDF5权重逐值等价**。这是已发布候选资产的存储形式，本项目没有量化既有模型。实际结构记录为research/model-options-v052/mobile-flatbuffer.json，检查脚本inspect_mobile_yamnet.py可复现。

预先固定的1e-4仍用于检验严格数值接近，不因发现量化而放宽到能通过为止。若失败，应报告差异及0.35窗口决策变化，并另行研究质量/资源权衡；数值不等价既不能被掩饰，也不自动等于所有识别任务不可用。候选不进入默认后端。

## 其他候选：PANNs

PANNs作者提供527类音频标记模型及部分逐帧检测模型。代码MIT与模型许可应分别核对：作者Zenodo记录3987831的API返回模型许可CC BY 4.0；MobileNetV2文件20,834,417字节，公开MD5为838421a9262cce976aa247946d6e2983，Cnn6文件23,698,321字节、MD5为e25e26b84585b14c7754c91e48efc9be。这些公开MD5只用于下载一致性，后续仍应计算SHA256。[作者仓库](https://github.com/qiuqiangkong/audioset_tagging_cnn)、[MIT文本](https://github.com/qiuqiangkong/audioset_tagging_cnn/blob/master/LICENSE.MIT)、[作者模型记录](https://zenodo.org/records/3987831)、[记录API](https://zenodo.org/api/records/3987831)。

不能将作者发布的整体AudioSet mAP直接换算成日本救护车警笛检出率，或与本项目小样本数字直接排名。PANNs类别索引、前处理和时间范围与YAMNet不同，必须按标签名称/ontology匹配，不能套用390/302。官方MobileNetV2实现还依赖torchlibrosa前处理；现有39.pt环境是冻结PyTorch1.13.1 CPU且未安装torchlibrosa/librosa，不能为候选破坏旧环境。[模型实现MobileNetV2](https://github.com/qiuqiangkong/audioset_tagging_cnn/blob/master/pytorch/models.py#L1368)。

下一步门槛：隔离候选依赖、固定官方代码提交和所有摘要、使用可限制反序列化的读取方式、核实527类映射和推荐采样率/输入长度，再以同一组录音进行有解释范围的CPU分数对照。尚未下载PANNs权重、没有运行结果，不把调查当实验。

## Android 条件与限制

这台电脑的ANDROID_HOME/ANDROID_SDK_ROOT未设置，标准用户Android/Sdk目录不存在，命令路径未找到adb或gradle；项目.runtime也没有SDK/Gradle。只检查了这些相关位置，没有扫描其他项目。没有Android真机操作，也没有APK构建验证。

SDK需要本人审阅许可；目前本人无法操作，按其“许可证确认需要本人”的规则，记录为待确认，**没有代为接受SDK协议或绕过检查**。因此优先完成可在当前Windows环境验证的官方移动模型数值研究，不交付未经构建的APK。[Android SDK许可第2节](https://developer.android.com/studio/terms)。

Android音频焦点可请求临时duck，但音频焦点交互受系统版本和被影响播放器行为限制。官方文档列出语音内容等不自动duck的情况，以及面向Android15及以上时请求焦点的前台条件。由此不能推断本原型能够把任意其他应用精确设为50%，也不能照搬Windows会话控制方案。未来先做静音本地文件模式；真正提示/内置音乐由本人明确启用后室内验证，不调用全局媒体音量来冒充独立应用控制。[官方音频焦点指南](https://developer.android.com/media/optimize/audio-focus#automatic-ducking)。
