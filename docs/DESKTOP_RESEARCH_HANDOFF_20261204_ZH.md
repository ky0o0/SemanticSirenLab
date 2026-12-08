# 台式机研究交接 · 12 月 10 日队列

**这批可独立执行的工作已结束。** 台式机工作分支为 `research/ai`，本地 HEAD 为 `ae218377f960ca89b63520122b15f3455dc41a64`。本批新增研究数据、脚本和文档保存在工作区，已有未提交修改同时保留。只取 HEAD 会遗漏本批成果。截止时间为 2026-12-10 06:00 JST，本轮提前收尾。没有新建定时任务、推送、安装依赖、播放音频或打开麦克风。保留生产模型和默认参数。

## 逐项证据及接手状态

| 项目 | 做到哪一步 | 接手入口 |
|---|---|---|
| 0　已批准的 post-hoc | 此项已有独立结果。本轮引用旧报告，未再打开留出测试录音、特征或逐条分数。 | [既有 post-hoc 报告](../research/data/posthoc-yamnet-window-peaks/REPORT_ZH.md) |
| 1　短促喇叭 | 30 份训练、6 份验证，三个时长组、三个阈值、三个步长。训练、验证和合并分别报告，空分母留空。时长依据同一 occurrenceID 的切片跨度，缺单次鸣响起止。 | [原预声明](../research/protocols/horn-duration-gap-r1.json) · [分组报告](../research/data/horn-duration-gap-r1/REPORT_ZH.md) · [81 行分组结果](../research/data/horn-duration-gap-r1/rates.csv) |
| 2　SNR | 8 个 Horn 和 8 个 Siren 探索来源各配两个背景、四个数字电平比。128 个配对条件来自这 16 个来源。复用既有 ±5 dB，新增 +10 和 0 dB 推理。每份素材按重叠区 RMS 混合，自身底噪也计入素材能量。 | [预声明](../research/protocols/snr-gap-dec10.json) · [逐录音首次越线与对照](../research/data/snr-gap-dec10/per-source.csv) · [各条件分子、分母和时刻](../research/data/snr-gap-dec10/groups.csv) · [首次执行失败](../research/data/snr-gap-dec10/attempt-1.txt) |
| 3　门控与冷却 | 复用已冻结的 27 条数字策略序列和 18 个理想读边界条件。提示尾部 350 ms 加新上下文 975 ms 名义合计 1.325 s。240 ms 提示条件下，按已有数字读块边界，从提示开始到首个可提交窗为 1555.01–1561.02 ms。 | [原研究及假设](COOLDOWN_D109_ZH.md) · [策略逐步轨迹](../research/data/cooldown-d109/traces.csv) · [边界计算](../research/data/cooldown-d109/ideal-echo-boundaries.csv) |
| 4　MN04 对照 | 同 36 份来源、同一批 604 个窗，保留 16 kHz 输入及重采样 32 kHz 输入的哈希。两模型共有 81 行分组对照。 | [预声明](../research/protocols/mn04-duration-dec10.json) · [配对结果](../research/data/mn04-duration-dec10/paired-rates.csv) · [逐窗数据](../research/data/mn04-duration-dec10/windows.csv) |
| 5　R100 / R101 | 从源码独立重跑 32 个消融条件和 12 个边界条件，分别与自己的历史基准对照。两份 analysis.json、两份 paired-contrasts.csv 均逐字节一致。首次失败也已留档。 | [预声明](../research/protocols/replay-r100-r101-dec10.json) · [成功/失败、环境及逐文件 SHA](../research/verification/replay-r100-r101-dec10/audit.json) |
| 6　协议及模型哈希 | 收尾盘点共 94 份协议、方法及归档副本和 11 份模型相关清单及副本。98 份有 HEAD 基准的文档中，61 份原字节一致、37 份仅换行不同。8 份独立旁文件全部匹配。两项历史 JAR 引用与当前构建不同，详见下节。 | [逐项清单](../research/verification/freeze-audit-dec10/inventory.csv) · [检查程序](../scripts/verify_freezes_dec10.py) |
| 7　E121 盲评准备 | 已核对 27 份原录音 SHA 与两目标的 54 行音频、来源、模型分数映射。人工判断全部待填。 | [本机听评表](../.runtime/e121-review-pack/review.html) · [独立分数清单](../.runtime/e121-review-pack/sources-and-scores.csv) |
| 8　E123 盲评准备 | 两份保存的日本实地录音 MP3 预览，保留来源元数据与原字节。固定文件模式真实计算 53 和 42 个窗口，生成四行空白判断。两份录音今后属于已做过模型推理的候选。保留采集时尚未评分的原记录。 | [原来源和许可](JAPAN_CANDIDATES_E123_ZH.md) · [听评准备协议](../research/protocols/e123-review-pack-dec10.json) · [本机听评表](../.runtime/e123-review-pack/review.html) · [独立分数清单](../.runtime/e123-review-pack/sources-and-scores.csv) |
| 9　E131 r2 / E132 三语报告 | 中文、日文、英文报告均已保存。按相同顺序核对 14 行数值和 8 个证据链接，仅比较报告文本。 | [中文](E131_R2_E132_RESULTS_ZH.md) · [日本語](E131_R2_E132_RESULTS_JA.md) · [English](E131_R2_E132_RESULTS_EN.md) |
| 10　有效规则与历史公告 | 顶层保留当前规则，旧文档完整归档。10985 字节的归档 SHA-256 为 `9dddb4d1afcf2f2d8311f20d59ea3035fa4fdefccfe85c7b065fb8bba11785f1`。 | [当前规则](../AGENTS.md) · [旧公告原文](history/AGENTS-before-20261204.md) |
| 11　公开合规 | 工作区依项目政策复查，按文件名盘点忽略区，沿用同一 HEAD 已保存的全历史审查证据。具体范围和风险见下节。 | [发布政策](../config/publication-policy.json) · [全历史审查](PUBLICATION_AUDIT_20261204_ZH.md) · [本地复查摘要](../.runtime/publication-dec10/summary.json) · [本地命中清单](../.runtime/publication-dec10/worktree-findings.csv) |
| 12　交接 | 本文及队列记录是下次接手入口。本地听评材料和含私人文件名的审查清单位于 .runtime，普通源码快照不含这些材料。 | [逐项状态](../TASK_QUEUE.md) |

## 结果怎么解释

阈值取 ≥0.20、步长 480 ms 时，合并训练与验证后，两模型在同一片段上至少一个窗越线的数量如下。不同模型的同一数值阈值没有做等效校准。

| 元数据跨度 | 来源数 | 原版 YAMNet | EfficientAT MN04 |
|---|---:|---:|---:|
| <200 ms | 1 | 0/1 | 0/1 |
| 200–500 ms（含端点） | 8 | 4/8 | 0/8 |
| >500 ms | 27 | 21/27 | 7/27 |

最短组只有一个来源；无法据此估计短喇叭的总体漏检率。一次长的标注跨度也可能包含多声鸣笛及中间停顿。[全部步长及阈值](../research/data/mn04-duration-dec10/paired-rates.csv)

城市背景下按 +10、+5、0、−5 dB 排列，原版 YAMNet 的喇叭越线数为 **3、2、2、0 / 8**，警笛为 **6、7、5、4 / 8**。警笛在 +5 dB 比 +10 dB 多一份越线，保留该现象。人群背景喇叭为 **2、1、1、1 / 8**，警笛为 **7、5、5、3 / 8**。各条件的对应纯背景对照均未越线。两个背景不足以估计现实误报率。首次越线时间取合格窗口读末相对于素材插入的时刻，仅在越线素材中计算中位数。例如城市警笛从 +10 到 −5 dB 分别为 0.895、0.895、0.895、2.335 秒，未越线的行保留空值。[按来源查看](../research/data/snr-gap-dec10/per-source.csv)

共享 8 秒冷却抑制第二次提示音：首次提示后在冷却期内换类别，或首类持续时第二类出现，都可能仅播放一次提示。第二个目标仍可使警告状态激活并降低音乐。数字门控没有测量耳机和麦克风之间的声学回声，也没有实测从街道声音到人耳提示的延迟。[策略条件与边界](COOLDOWN_D109_ZH.md)

R100 的首次重跑在先前增益曲线哈希处停止。主环境 NumPy/SciPy 为 1.24.4/1.10.1，随后用项目已有的 1.26.4/1.11.4 环境完整复现 R100、R101。两套环境并非只差一个包，因此未给某个库单独归因。[重跑与历史文件哈希](../research/verification/replay-r100-r101-dec10/audit.json)

## 完整性与公开范围

- 原版 YAMNet HDF5、Semantic Hearing 39.pt、EfficientAT MN04 / MN10 权重及当前 Float LiteRT 文件有本地字节哈希对照。哈希相符只说明与登记版本相同。两项未匹配的历史 JAR 为 R98 执行协议所列 `15eabdda0097…` 和 D112 所列 `fe228a654e2c…`，当前构建为 `e96d7681a66b…`。另有一份 Semantic Hearing 源码下载包未在登记位置找到，已展开源码与可用权重分别核对。[详细记录](../research/verification/freeze-audit-dec10/inventory.csv)
- 逐项清单区分原字节、换行或规范化 JSON、历史快照与 Git 版本、相对首次提交有改动、缺原件、封存跳过及无法绑定本地文件的摘要。历史模型输入数组、来源分组的派生摘要等保留原值。本轮没有为验证这些摘要重建特征或打开留出集；其中未逐个复算的条目不能作为完整通过的证明。
- 同一 HEAD 的前次审查覆盖 6813 个可达 Git 文件对象。旧提交 `2c892b3`、`4fe8cd6` 含一份 `samples/japanese-ambulance-preview.mp3`，其对象在当时本地缓存的 origin/main 历史中未发现。当前工作区两处用户目录形式命中均为检查脚本匹配通用目录前缀。忽略区含音频、权重或特征、归档及凭证候选，只检查名称。239 张图片仍需逐图确认隐私与权利。复查未联网，远端当前状态未经核实。[本地历史及范围](PUBLICATION_AUDIT_20261204_ZH.md) · [私有风险文件名清单](../.runtime/publication-dec10/ignored-risk-names.csv)

## 需要人完成的部分

1. 打开 E121、E123 听评页，填写审核者代号，手动播放每段，并分别判断喇叭和警笛。听不清可填“不确定”。先导出审核 CSV，再看模型分数。两套共有 29 份录音、58 个目标判断。E123 一份为 CC0，一份为 CC BY-NC，仅备本机非商业教育用途。
2. 若报告需要“单声喇叭实际有多长”，由人对训练/验证来源独立标注每次鸣响起止。当前整段有无听评表不采集这些边界，两类标注不能互相替代。
3. 计划发布带图材料时，由人审阅图片内容和许可，再决定具体发布文件。保留旧历史与本地材料，不整库上传。真实耳机、麦克风和听觉验收仍归 ThinkPad 组与本人，本轮没有硬件验收结论。
