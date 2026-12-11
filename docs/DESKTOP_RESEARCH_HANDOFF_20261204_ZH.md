# 台式机研究交接 · 2026-12-11 更新

**当前工作已收尾。** 台式机分支为 `research/ai`。12 月 4 日研究成果已在本地提交 `0462ad2` 并于 12 月 8 日发布。12 月 11 日听评原件及冻结方法在 `b1e7d37`，逐段分析在 `dc55588`，失败案例说明在 `4cf6339`。公开 `main` 的 `ea651f2` 已包含此次听评研究结果。项目内本地原始 CSV 保留审核时间与代号，公开快照提供研究数据、方法和原件哈希。以下表格同时保留早期实验的接手入口。[研究总结果](../RESULTS.md) · [公开研究快照](https://github.com/ky0o0/SemanticSirenLab/commit/ea651f2212a17178b4cd693d98f24ef2e3d922ec)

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
| 7　E121 人工听评 | 27 段、54 项判断已完成。48 项明确、6 项不确定；两类的三个不确定项均来自第 21、22、26 段。原件字节及录音身份已核对。 | [分组计数](../research/data/review-comparison-dec11/counts.csv) · [不确定项](../research/data/review-comparison-dec11/uncertain.csv) |
| 8　E123 人工听评 | 两段日本录音共 4 项均已填写。人工均为有警笛、无喇叭，模型在 0.20 下两类均一致。两段在听评前已有模型分数，不能当成未接触的确认集。 | [原来源及许可](JAPAN_CANDIDATES_E123_ZH.md) · [逐段人工与模型结果](../research/data/review-comparison-dec11/per-recording.csv) |
| 9　E131 r2 / E132 | 冻结骨干，180 份训练、36 份验证，36 份留出录音一次性评价。内部特征头在验证集两类排序均与原版持平。E132 两个迁移头十类宏 F1 为 0.7936、0.5948，无法作原版同口径优势声明。 | [中文](E131_R2_E132_RESULTS_ZH.md) · [日本語](E131_R2_E132_RESULTS_JA.md) · [English](E131_R2_E132_RESULTS_EN.md) |
| 10　有效规则与历史公告 | 顶层保留当前规则，旧文档完整归档。10985 字节的归档 SHA-256 为 `9dddb4d1afcf2f2d8311f20d59ea3035fa4fdefccfe85c7b065fb8bba11785f1`。 | [当前规则](../AGENTS.md) · [旧公告原文](history/AGENTS-before-20261204.md) |
| 11　公开合规 | 工作区依项目政策复查，按文件名盘点忽略区，沿用同一 HEAD 已保存的全历史审查证据。具体范围和风险见下节。 | [发布政策](../config/publication-policy.json) · [全历史审查](PUBLICATION_AUDIT_20261204_ZH.md) · [本地复查摘要](../.runtime/publication-dec10/summary.json) · [本地命中清单](../.runtime/publication-dec10/worktree-findings.csv) |
| 12　海报与交接 | 已准备供 12 月 2 日海报后续修订采用的证据清单。原海报保留。台式机的听评资料已归档，旧队列中要求填写听评表的事项已经完成。 | [海报可更新项](POSTER_DEC02_UPDATE_CHECKLIST_ZH.md) · [分阶段开发状态](../DEVELOPMENT_STATUS.md) |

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

12 月 11 日新增听评显示两类错误来自部分相同录音。第 11 段警笛漏检同时喇叭误报。两段人工确认的喇叭在 0.20 和 0.10 均无检出；已探索样本只有两段喇叭阳性，阈值选择和总体性能仍无充分依据。逐段结果、分组计数、冻结方案及原件哈希均可追溯。[听评与失败案例](../research/data/review-comparison-dec11/REPORT_ZH.md) · [方案与哈希](../research/protocols/review-comparison-dec11.json)

- 原版 YAMNet HDF5、Semantic Hearing 39.pt、EfficientAT MN04 / MN10 权重及当前 Float LiteRT 文件有本地字节哈希对照。哈希相符只说明与登记版本相同。两项未匹配的历史 JAR 为 R98 执行协议所列 `15eabdda0097…` 和 D112 所列 `fe228a654e2c…`，当前构建为 `e96d7681a66b…`。另有一份 Semantic Hearing 源码下载包未在登记位置找到，已展开源码与可用权重分别核对。[详细记录](../research/verification/freeze-audit-dec10/inventory.csv)
- 逐项清单区分原字节、换行或规范化 JSON、历史快照与 Git 版本、相对首次提交有改动、缺原件、封存跳过及无法绑定本地文件的摘要。历史模型输入数组、来源分组的派生摘要等保留原值。本轮没有为验证这些摘要重建特征或打开留出集；其中未逐个复算的条目不能作为完整通过的证明。
- 同一 HEAD 的前次审查覆盖 6813 个可达 Git 文件对象。旧提交 `2c892b3`、`4fe8cd6` 含一份 `samples/japanese-ambulance-preview.mp3`，其对象在当时本地缓存的 origin/main 历史中未发现。当前工作区两处用户目录形式命中均为检查脚本匹配通用目录前缀。忽略区含音频、权重或特征、归档及凭证候选，只检查名称。239 张图片仍需逐图确认隐私与权利。复查未联网，远端当前状态未经核实。[本地历史及范围](PUBLICATION_AUDIT_20261204_ZH.md) · [私有风险文件名清单](../.runtime/publication-dec10/ignored-risk-names.csv)

## 需要人完成的部分

1. 本轮 58 项听评均已提交，包括 6 项有效的“不确定”，无需重填。本人如决定更新海报，可从清单选择采用内容，并注明发表后补充证据的日期。[海报可更新项及依据](POSTER_DEC02_UPDATE_CHECKLIST_ZH.md)
2. 若报告需要“单声喇叭实际有多长”，由人对训练/验证来源独立标注每次鸣响起止。当前整段有无听评表不采集这些边界，两类标注不能互相替代。
3. 计划发布带图材料时，由人审阅图片内容和许可，再决定具体发布文件。保留旧历史与本地材料，不整库上传。真实耳机、麦克风和听觉验收仍归 ThinkPad 组与本人，本轮没有硬件验收结论。
