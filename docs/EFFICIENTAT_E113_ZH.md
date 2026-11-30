# E113/E114：EfficientAT 与原版 YAMNet 的短窗口对照

2026-12-01 JST。本阶段实际完成两种官方预训练模型的2850次研究条件推理、32个官方加载／时长控制。默认App仍使用原版YAMNet；没有修改官方权重、网络或现有稳定版本，没有开启麦克风和播放设备。

## 可以得出的结论

目前MN04没有显示直接替代当前实时模型的明显综合优势；MN10在本机CPU浮点32、约0.975秒输入下出现严重的全类别高分现象，需要继续研究。不能据此宣称EfficientAT整体劣于YAMNet，也不能用相同0.20阈值假定不同模型经过了等效校准。5秒整段结果与短窗最大值的统计方式不同。

E113固定75个已有真实ESC片段、65个原始来源组。32段car_horn、28段siren及各5段engine/rain/wind；不是75次独立实景实验，不知道警笛国别，不能作为日本救护车专项验收。每段9个自然窗口，共675个原版YAMNet上下文；原75个补零尾窗全部排除。EfficientAT每种模型有675个native32、675个band16及75个whole5s条件。它们不是新录音。

## 固定版本、输入与方法

- 官方源码固定a425fdce92572e602a1d5634799bd9f1f2efa806，发布v0.0.1的mn04_as_mAP_432.pt与mn10_as_mAP_471.pt。完整URL、大小和本地计算SHA在config/efficientat-research.json；不是上游签名校验值。
- 源码原件留在忽略目录.runtime，每次核对归档及全部Python／CSV文件；严格完整加载527类权重，禁止静默丢弃分类层。网络与官方前端未改。
- 复现原生产准备：全段0.98峰值上限、复制单声道为双声道、PCM16往返，再用42998帧上下文／21168帧步长。复制声道不是双耳录音。
- 每一原YAMNet输入15600帧float32的SHA必须与旧实验完全一致，才复用旧分数；675上下文均通过。不是仅比较文件名。
- native32从同一44.1kHz PCM重采样到32kHz；band16从完全相同YAMNet的16kHz输入上采样；均用31200帧。重采样范围保护增益逐项保存，未对不同模型独立响度归一化。whole5s使用整个5秒片段，作为上下文差异控制。
- CPU单线程，PyTorch1.13.1+cpu／TorchAudio0.13.1+cpu／TorchVision0.14.1+cpu；研究venv只读复用项目原CPU torch，其余依赖单独安装，原TF与Float环境未变。无需RTX。
- AudioSet MID匹配类别：EfficientAT Siren396、CarHorn308；YAMNet分别390、302。不能直接复制索引。分数为独立sigmoid，不是已校准的识别置信度。

## 真实时间数据

| 模型／输入 | 次数 | 平均ms | P50ms | P95ms | P99ms | 最大ms |
|---|---:|---:|---:|---:|---:|---:|
| MN04 native32／975ms |675|7.860|7.735|8.709|10.940|13.487|
| MN04 band16／975ms |675|7.777|7.676|8.614|10.081|15.043|
| MN04 整段5秒 |75|24.775|24.462|27.235|30.361|37.206|
| MN10 native32／975ms |675|13.557|13.480|14.368|15.678|17.376|
| MN10 band16／975ms |675|13.508|13.389|14.479|15.689|19.499|
| MN10 整段5秒 |75|49.284|48.880|52.208|58.908|71.605|

时间含官方mel前端和网络，不含文件读取／重采样／IPC。重采样时间另存CSV。native32平均RTF为0.00806和0.01390；这是离线上下文长度分母，滑窗还须按480ms步长计算负载，不能把RTF当警告响应时间。峰值RSS约224.7／245.6MiB，进程含研究库与数据，不是模型张量大小。

每候选仅一次新进程初始化：MN04 2639.95ms／首零输入15.24ms，MN10 1739.39ms／18.80ms。包括导入、源码校验和加载，顺序／OS缓存不同，不足以形成冷启动排名，也不能直接与D112模型内部初始化时段相比。参数分别983599／4876831。没有手机或ThinkPad实测。

## 分数行为，不是检出率

在32段car_horn元数据片段中，原YAMNet自然窗最大Horn分数>=0.20有24段；MN04的native32／band16／whole5s分别10／7／15段。MN10短窗为32段，但其所有675个native32和所有675个band16窗口中，全部527类都>=0.20，不能当作检测成功；whole5s为11段。

在28段siren元数据片段中，原YAMNet有28段Siren越线；MN04三条件为26／25／27段；MN10短窗同样受到全类别异常影响，whole5s为27段。负背景没有经过多标签／时间轴人工审核，不把越线称为真实误报或漏报。

## 异常控制 E114

看到异常后、控制推理前，以212cbf8固定新协议。取清单首个horn和首个engine来源，不筛选高分成功样本；两模型各比较原始前缀0.975/1.5/2/3/5秒及三种明确标注的补零／重复10秒控制，共32条件。

使用官方get_model(pretrained_name=...)从相同本地缓存加载原权重，禁止再下载；官方全部state_dict与严格适配器逐项相同。官方mel、forward、sigmoid与适配器的完整527维最大差为0。MN10两个来源在0.975、1.5、2秒时均527类越线，3秒时分别86／171类，5秒为0／2类。给同一975ms片段补零到5秒后不再全类别饱和。

证据支持“该权重／官方计算路径对短上下文存在强烈敏感性”，排除了本次适配器错类索引／漏加载权重的解释；没有定位到唯一网络层或证明是某个声学原因。补零不是凭空得到真实背景，也不能把它包装成已经解决实时识别问题。全部失败保留。

## 复现与安全

SetupEfficientATStudy.cmd准备项目局部环境及固定官方文件；重复执行校验并复用已下载文件。scripts/efficientat_study.py run --model mn04_as或mn10_as会跳过完整来源检查点；report只读保存结果。scripts/verify_efficientat_research.py独立核对2850个527维结果、2700个旧分数映射、32控制与源码变化拒绝，不进行AI推理。绘图脚本只读CSV。

官方源码MIT文本见vendor/licenses/EfficientAT-LICENSE.txt。官方研究发布提供权重，但发布正文未另列权重／训练数据权利说明；不把代码MIT解释为已核清所有训练数据权利。所有外部权重、原音频和完整检查点仅本地；公开仓库只含脚本、数字结果、来源与自绘图。

最初两次环境准备分别遇到嵌套venv不继承父venv的torch、TorchVision缺requests；均发生在模型推理前，记录initial-environment-failure.json。修好隔离依赖后才完成本批数据。没有重跑旧YAMNet实验。

## 官方依据及Android边界

[原论文v3](https://arxiv.org/html/2211.04772v3)第3.1/3.2节说明AudioSet弱标签、32kHz前端；第4/5节说明知识蒸馏及MobileNet宽度缩放。其论文指标属于原AudioSet研究，不是本项目的交通识别成绩。[固定源码推理](https://github.com/fschmid56/EfficientAT/blob/a425fdce92572e602a1d5634799bd9f1f2efa806/inference.py)、models/preprocess.py、models/mn/model.py给出本次所用计算路径。

[PyTorch对应版本](https://docs.pytorch.org/get-started/previous-versions/)用于匹配研究运行库。[ExecuTorch Android官方文档](https://docs.pytorch.org/executorch/stable/using-executorch-android.html)提供Android运行路线；本研究的PyTorch1.13环境不能直接当成该新版导出环境。前端STFT／mel、短上下文行为、导出逐分数一致性、设备内存和真实警告延迟都未验收，没有声称生成可用APK。
