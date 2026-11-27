# 官方模型核查与技术来源

核查日期：2026-11-27。固定代码版本与文件哈希见 `vendor/manifest.json`。

源文本哈希统一CRLF→LF后计算，避免不同Git换行设置导致迁移误报；仅规范校验时的换行，不编辑上游源文件。checkpoint与wheel二进制按原始字节校验。

| 项目 | 已确认事实 / 来源 |
|---|---|
| 研究 | Bandhav Veluri, Malek Itani, Justin Chan, Takuya Yoshioka, Shyamnath Gollakota. *Semantic Hearing: Programming Acoustic Scenes with Binaural Hearables*, UIST 2023. [DOI](https://doi.org/10.1145/3586183.3606779)，[论文完整HTML](https://arxiv.org/html/2311.00320v1)，[官方网站](https://semantichearing.cs.washington.edu/) |
| 代码和模型 | [官方仓库](https://github.com/vb000/SemanticHearing)，commit `07e9786c7a741f0a7c722dcde66a2679ca068c50`。README Evaluation 指向 [39.pt](https://semantichearing.cs.washington.edu/39.pt)，22,175,577字节；SHA256 `f0328655691378a65516ec08add170bcf474ba41bb2d475af7a7c63bf2478a21`。文件名39不等同于有单独发布版本号。 |
| 依赖 | 官方 README 推荐 Python3.8；requirements 固定 torch1.13.1、torchaudio0.13.1，其余大多未固定。原仓库并非完整锁定可复现环境。这里使用官方 CPU torch1.13.1+cpu 与兼容的 CPython3.10.11 Windows wheel，已实际验证。[PyTorch历史版本](https://pytorch.org/get-started/previous-versions/)，[Python Windows NuGet说明](https://docs.python.org/3.10/using/windows.html#the-nuget-org-packages) |
| 输入 | `dcc_tf_binaural.Net`，float32 `[batch,2,samples]`，标签 `[batch,20]` multi-hot；应用选 siren one-hot。配置采样率44100Hz，双通道联合处理。音频按PCM归一化到约[-1,1]；应用无AGC、无自动逐块归一化。 |
| 输出 | `predict` 返回音频与 enc/dec/out 三类状态；音频 `[batch,2,samples]`，Tanh；`forward` 返回字典 `x`。仅CPU、eval、inference_mode、严格 state_dict 加载；不训练、不转换权重、不重新设计网络。 |
| 流式 | 配置 L32、dec_chunk_size13，应用每次输出416帧（9.433ms）。输入窗口480帧 = 前32 + 当前416 + 后32；32帧lookahead约0.726ms。整段开头/结尾补零，连续块保留全部官方状态，仅在新会话和AI切换时清零。测试与原版整段forward数值对齐。 |
| 类别顺序 | 以 `src/training/datasets/curated_binaural.py` 的 labels 为准；不可按 Classes.yaml 或字母重新排序。siren 是**零基索引16**，不是救护车或日本警笛专用类别。 |
| 许可证 | 官方仓库根LICENSE为MIT，Copyright(c)2022 Bandhav Veluri，完整保留。checkpoint下载页面/README没有另列独立权重许可证，不能把论文CC BY4.0自动当作权重许可。SpeechBrain0.5.14 MIT源码与许可保留在vendor/speechbrain。依赖的分发许可证保留在各自安装包；Python PSF许可位于.runtime/python310/tools/LICENSE.txt。 |

20类官方顺序：alarm_clock, baby_cry, birds_chirping, cat, car_horn, cock_a_doodle_doo, cricket, computer_typing, dog, glass_breaking, gunshot, hammer, music, ocean, door_knock, singing, siren, speech, thunderstorm, toilet_flush。

## 轻量推理加载的边界

原网络文件顶层还导入 TorchMetrics、SpeechBrain、torchaudio、房间声学评估代码，后者连带训练/数据工具。为避免安装 TensorFlow、训练数据和房间模拟编译器，本项目**不编辑上游文件**：`backend/model.py` 从经哈希校验的原文件选取完整AST类/函数节点，原样执行；从官方 SpeechBrain0.5.14 wheel 保留完整 Transformer.py，执行其中原版 PositionalEncoding 类。未替换任何网络运算、层或参数。训练用优化器、损失、评估函数不会导入或调用。此加载方式与直接import整个官方训练模块不同，已注明并用原forward/流式对齐测试检查。

## 不可外推的结论

论文报告的手机运行时间及效果来自论文的模型配置、运行时、耳位双耳硬件和数据，不能移用为本机或本App性能。仓库当前checkpoint的model_dim256也不应直接等同于论文中用于某些手机基准的D128模型。

普通立体声麦克风也未必位于两耳；单声道复制只有相同左右信号，丢失原始耳间时差/电平差，不能提供真实双耳空间线索。日本「ピーポー」属于广义siren的适用性假设，需要多场景独立实录、无警笛负样本和人工听评验证。当前只有单条日本录音的模型运行证据。

Python3.10与PyTorch1.13属于历史兼容环境。运行时只用于本地研究，不加载任意外部 `.pt`；先核验固定官方文件SHA256再反序列化。升级依赖前应保留基线并重新验证，不能盲目替换最新版。
