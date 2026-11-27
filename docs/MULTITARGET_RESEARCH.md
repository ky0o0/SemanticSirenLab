# 三种警告音与模型边界

日期：2026-11-28，日本时间。先记录官方能力与本轮适配；实验成绩只有实际运行后才加入结果文档。

## Semantic Hearing原模型

固定源码07e9786，`src/training/datasets/curated_binaural.py::labels`中car_horn=4、siren=16（零基），共20类，没有bicycle_bell。不能把一般警笛标签称为日本救护车专门分类器，也不能用music等无关类别替代自行车铃。

`semaudio_binaural_base.py::get_label_vector`明确生成multi-hot；`load_sample`按所选类别将目标轨相加，Net的label_embedding接受20维向量。但39.pt对应config的train_data_args没有显式max_num_targets，而数据集构造默认1。故多类向量在接口上可运行，**不能仅据此认定checkpoint有可靠多目标泛化**。联合和独立条件推理须分别实测质量、开销与失败情形。

适配层保留完整原Net定义/权重/forward/predict。单次联合向量输出一条联合波形，不能从它伪造各类别独立波形。独立策略共享不可变eval网络权重，但分别保留标签、输入缓冲和三个官方流式状态；输出各类真实波形并直接求和，原始和可能超过±1，播放仍受既有增益/限幅控制，文件指标使用未限幅浮点波形。背景重复残留和叠加失真需要报告，不假设求和就优于联合。

来源：[固定官方标签](https://github.com/vb000/SemanticHearing/blob/07e9786c7a741f0a7c722dcde66a2679ca068c50/src/training/datasets/curated_binaural.py)、[multi-hot/目标求和](https://github.com/vb000/SemanticHearing/blob/07e9786c7a741f0a7c722dcde66a2679ca068c50/src/training/datasets/semaudio_binaural_base.py)、[配置](https://github.com/vb000/SemanticHearing/blob/07e9786c7a741f0a7c722dcde66a2679ca068c50/experiments/dc_waveformer/config.json)。

## YAMNet独立识别

采用Google官方原Keras权重和固定原源码；使用独立CPU环境，不更换PyTorch提取器。官方521类表中Bicycle bell=198，Vehicle horn, car horn, honking=302，Siren=390。分数来自sigmoid，未跨类校准，不能写成存在概率或交通安全置信度。本项目不训练或微调它。

输入是16kHz单声道。特征帧25ms/10ms，96帧特征片段覆盖0.96秒，完整首片段需0.975秒波形，步进0.48秒。因此几毫秒模型计算并不意味着短铃声几毫秒检出；要加上窗口收集/调度等待，并对突然出现/消失单独实测。离线不足窗口的零填充须标记，Live首个完整窗口前不能伪造分数。

YAMNet只输出分类分数/嵌入/特征，不输出分离波形。不把门控原混音、声音提示或分类结果冒充铃声提取；目前铃声仅作为实验性识别模块，单独选择它时没有提取音频。

来源：[官方类别表](https://github.com/tensorflow/models/blob/c14bf9ad91962cf189f9f58db2132c06247fcd53/research/audioset/yamnet/yamnet_class_map.csv)、[参数](https://github.com/tensorflow/models/blob/c14bf9ad91962cf189f9f58db2132c06247fcd53/research/audioset/yamnet/params.py)、[特征/填充实现](https://github.com/tensorflow/models/blob/c14bf9ad91962cf189f9f58db2132c06247fcd53/research/audioset/yamnet/features.py)、[官方模型卡局限](https://github.com/tensorflow/tfhub.dev/blob/master/assets/docs/google/models/yamnet/1.md)。

官方代码Apache-2.0原文随下载保留；权重从官方README的Google Storage链接取得，首次HTTPS下载计算并固定SHA256，未把它称为发布方签名摘要。模型卡未能提供独立权重许可文本，因此权重只在本机授权研究使用，**不进入Git/源码包**；下载来源、实际哈希及许可边界在vendor/yamnet-manifest.json。下载访问不要求上传录音。

## 其他分离技术的可行性

AudioSep是原作者提供的文字条件分离模型，官方pipeline允许CPU、32kHz输入，并提供分块以减少内存；这与YAMNet分类不同。其ResUNet30与CLAP条件编码仍需另一个较大的预训练系统，当前没有本机铃声质量/实时性能证据，不能仅凭“描述任意声音”就声称可靠铃声分离。FlowSep又涉及潜空间/声码器与生成式重建，不能当作保证保留原始警告声的轻量方案。本轮先保持现有核心并完成独立识别与受控对照，不用未经验证的分离器替换Semantic Hearing。

来源：[AudioSep官方推理与CPU入口](https://github.com/Audio-AGI/AudioSep)、[官方配置](https://github.com/Audio-AGI/AudioSep/blob/main/config/audiosep_base.yaml)、[FlowSep官方说明](https://github.com/Audio-AGI/FlowSep)。以上是可行性分析，尚不是本项目实测成绩。
