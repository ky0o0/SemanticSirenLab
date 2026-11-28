# 保持官方原图的 CPU 浮点运行研究

本轮没有训练或改变 YAMNet 原始 HDF5 权重。默认检测入口仍是 TensorFlow/Keras；新增 `SetupFloatLite.cmd` / `StartFloatLite.cmd` 是隔离的实验性 CPU 入口，不能把本地转换文件称为官方直接发布的模型。39.pt 声音提取及全部旧成果继续保留。

此前官方移动样例的下载文件虽然输入输出为 float32，内部有 INT8 权重；732 相同波形窗出现最大 0.968214 分数差，127 窗两类 0.35 判定改变，失败记录保留。不能仅因更快而换成该资产，也不能没有标签就判断哪方更准确。

最初使用相同 HDF5 的官方兼容前端，在 732 录音窗通过预先固定的全521类绝对差 1e-4。但增加7个纯数学输入后，1200Hz 正弦和双音条件超出容差，最大0.000159204。该失败完整保存，没有放宽容差。它说明有限录音集上的通过不等于对所有输入保证一致；原先报告的通过仅限当时的732窗。

随后直接转换官方默认 `Params(tflite_compatible=False)` 图，保留原始前端与三输出、固定15600输入，不启用量化或优化配置。现代内建算子能够执行该图，所以不需要为了移动导出改用兼容前端。具体 API 与实际导出参数见 `scripts/export_float_setup.py`、配对实验见 `scripts/original_graph_control.py`，原始依赖及官方源码版本见 `vendor/yamnet-manifest.json`。历史官方导出路径见[固定版本 export.py](https://github.com/tensorflow/models/blob/c14bf9ad91962cf189f9f58db2132c06247fcd53/research/audioset/yamnet/export.py#L125)。本项目直接使用现有 TensorFlow2.15.1 API，没有安装 tensorflowjs/hub。

|实际配对条件|兼容前端 Lite 最大误差|原始图 Lite 最大误差|
|---|---:|---:|
|732录音窗 + 7数学向量，全521类|0.000159204（失败）|0.000066996（通过）|

这739个输入只来自45段既有录音、44个来源ID组及7数学向量；不是739段独立真实录音。两个候选均未改变这批输入两类0.35窗口判定，但这不是检出率或质量相等的全域保证。模型分数是 sigmoid 原始输出，没有人工审核事件标签，因此不报准确率、漏报率或误报率。

在同一 TensorFlow 进程轮换调用的包装耗时：Keras 平均8.111ms，兼容 Lite 4.905ms，原图 Lite 3.952ms（P99 4.649ms，最大4.976ms）。该进程同时装载多个模型，不能用它计算独立进程 RAM 节省，也不能当声学响应或 ThinkPad 成绩。

![实际误差和包装耗时](../research/figures/original-graph-v053.png)

原图导出文件 SHA256 为 `bb233646433d6e4dabb218dbb862908981fa9a6ff21564b30af6453c7f4863eb`；原始 HDF5 仍为 `13c3308955bbfaef262f175ac9c40e47b134573a93984f009220dd7cc12a1744`。转换文件仅存在本地 `.runtime`，Git 仅保存来源、SHA、转换/验证脚本及结果。隔离 ai-edge-litert2.4.1 进程又对7数学向量与原 Keras 全521类作交叉验证，最大差0.000066638，通过同一1e-4，未导入 TensorFlow。14项依赖的精确版本和wheel哈希见 `requirements-litert-lock.txt`，不要混入原环境或擅自升级。

实际 Java17 三次新建原图 LiteRT 后端分别2084.033、863.818、869.617ms；文件缓存未清除，不是冷启动。实际报告RSS约111.7–111.9MB。启动取消82.113ms，观察到的子进程和客户端线程均释放。此前兼容导出文件的独立运行研究（732窗，均值4.539ms）仍保存，但不能把其资源结果自动归给新原图文件。

真实GUI测试补充了模型批处理看不到的问题：24秒人工拼接警笛文件（同一5秒来源重复，不是独立实录）默认参数没有产生警告，后端跳过4窗；完成45窗但CSV只44行。单窗模型约4–5ms，现有数据不足以把约2.4秒输入停顿归因于模型、磁盘或Windows调度。失败截图 `research/screenshots-v053/float-file-default-no-alert-skipped4.jpg` 已检查不含私人路径或录音。后续先修复 latest 单槽导致的已完成结果遗漏、缺窗仍算连续证据的问题，并添加真实文件输入时钟诊断；不能调低阈值来掩盖失败。

新增完成结果FIFO只在文件/麦克风引擎启用，容量64、溢出明确失败并恢复音乐；实时输入队列仍容量1，不积压无限过时音频。缺失上下文会清除连续确认及低分保持证据；跳过窗口在终止状态中明确提示。实际 CPU 数字静音回归验证延迟消费者仍收到3个有序完整结果，缺窗不能凑成2窗确认；数字静音不能当真实无警笛准确率。

数据、失败设置、7向量全521参考、配对CSV及源SHA见 `research/data/original-graph-control-v053`、`float-setup-validation-v053`、`float-original-graph-setup-v053`、`original-graph-cross-runtime7-v053` 与 `research/verification/detection-v053`。没有打开实体mic、声音输出或接受 Android SDK 许可；真实试听、耳机/Spotify/浏览器及ThinkPad仍待本人。
