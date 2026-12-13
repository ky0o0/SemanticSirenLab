# 预警逻辑、来源复核与下一轮测量

本次工作基于提交 04441c6278e9c6e7a5834d4741addf19664c81db。保留既有权重、冻结协议、原始窗口、失败记录和已发布结果。新增的是事后复算和软件测试。旧实验没有使用这版新决策逻辑，不得把旧窗口结果写成新版实测。

## 复现与判读

在仓库根目录执行下列命令。标准库脚本只读文件，无须加载模型或接入音频设备。

```sh
python scripts/evidence_audit.py --check
python tests/test_evidence_audit.py -v
python scripts/evidence_audit.py
```

[复算代码](../scripts/evidence_audit.py) · [结果与逐组交叉清单](../research/data/remediation/results.json) · [V1 来源投影](../research/data/remediation/prior.csv)

- [人工复核](../research/data/review-comparison-dec11/per-recording.csv)有 29 段，以文件哈希配对两类。完整排除 3 段不确定记录。阈值 0.20 下，任一类整段峰值达到阈值为阳性，TP/FP/FN/TN 分别为 9/0/2/15。逐类看，警笛命中 8/9，喇叭 0/2，后者还有 1 次误报。E121 第 11 段只有喇叭越线，人工标为警笛。通用提醒可以在分类错误时命中。阈值 0.10 的合并结果为 9/1/2/14，不能据此选阈值或声称所有环境下低阈值无效。
- 在 [E140](../research/data/background-exposure-e140/background-files.csv) 按原字节匹配，只有 13 段、130 秒能从上面这批明确双阴性记录得到支持。其余文件不能自动赋阴性标签。片段峰值未包含实际提示次数，不能换算每小时误报。
- [E135](../research/data/masking-e135/inputs.json) 与 [E136](../research/protocols/masking-stride-e136.json) 共享喇叭混音上的 720 个窗口，逐个核对了输入哈希和两类分数。计算同类别首次越线时，要求窗口与插入片段有交集。余量为片段结束采样减读取终点，再除以 16 得到毫秒。150 ms 只是事后敏感性分析的预算，未测量真实延迟或人的需求。目标片段含背景，终点不是人工标注的鸣笛终点。

| 来源与步长 | 独立来源 ID | 混音条件 | 有越线 | 片段结束前越线 | 至少剩 150 ms |
|---|---:|---:|---:|---:|---:|
| 喇叭 480 ms | 8 | 48 | 11 | 6 | 3 |
| 喇叭 160 ms | 8 | 48 | 13 | 7 | 6 |
| 短喇叭 480 ms | 4 | 24 | 6 | 3 | 0 |
| 短喇叭 160 ms | 4 | 24 | 6 | 3 | 2 |
| 警笛 480 ms | 8 | 48 | 32 | 29 | 26 |

每个来源复用两种背景和三个电平。短片段行是子集。增加的三个有 150 ms 余量的条件来自三个来源。尚不能推断新来源收益，不能将 48 个条件当作独立录音。保留默认步长。

- [移动样例](../research/data/mobile-yamnet-v052/provenance.json) SHA-256 以 4d8b4a53 开头，和 V1 的依赖锁相同。以 Keras 为参照，在[配对的桌面输出](../research/data/original-graph-control-v053/windows.csv)中排除 7 条合成向量，仅比较 732 个相同输入录音窗的 390 与 302 通道。0.20 下有 78 窗至少一类判定改变，75 窗的逻辑或改变，其中 65 窗由阳转阴、10 窗由阴转阳。0.10 下逻辑或改变 46 窗。[原图浮点导出](ORIGINAL_FLOAT_V053.md)在这些窗的这两档均无判定翻转。原图结果不能担保 Android 兼容，分歧也不等于错误率。网页的十一类策略与桌面两类策略不可直接合并。

## 独立性检查

V1 的研究清单来自 [large](https://github.com/ky0o0/traffic-sound-guardian-v1/blob/e1b54b099a431a25bfba7e8a6d9c588a75af53d2/research/yamnet/large/RESULTS.json)、[scale](https://github.com/ky0o0/traffic-sound-guardian-v1/blob/e1b54b099a431a25bfba7e8a6d9c588a75af53d2/research/yamnet/scale/RESULTS.json) 和[自行车铃](https://github.com/ky0o0/traffic-sound-guardian-v1/blob/1145968e166c595689ed98d10496819534639177/research/bicycle-bell/results/20261102-v1/manifest.json)。脚本固定三个清单的 SHA-256。若保有上述版本的三个文件，按原相对路径放在同一目录，执行 `python scripts/evidence_audit.py --verify-prior 目录` 可核对 1570 行来源投影。非 Freesound 的名称只保留摘要。

[划分](../research/protocols/us8k-transfer-data-e130-r2.json)内的 252 个来源 ID 唯一，但训练 45/180、验证 3/36、测试 7/36 与 V1 已有来源交叉，测试目标类占 5/12。[已存字节清单](../research/verification/heldout-wav-acquisition-e132-r1/sealed-byte-audit.json)显示 138468 还存在相同文件哈希。V1 铃声测试正例 41/41 在 scale 中有相同字节。因此可以报告协议内一次性测试，不能声称项目历史上从未接触过，也没有证据证明训练直接使用了这些测试标签。保留原结果，不再把这批样本用作新确认性测试。

对新名单先运行 `python scripts/evidence_audit.py --screen roster.csv`。CSV 表头为 `role,source_group,sha256`。一行代表一个新来源，角色为 train、validation 或 test，来源按 freesound:数字 或 urtsed:S站点编号:YYYY-MM-DD 登记，摘要为源文件的 64 位小写十六进制 SHA-256。重复、未知格式、清单内交叉会令程序失败。通过只表示未命中现有清单。还要人工核对同一录音的裁切、转码、采集者和会话，保存冻结名单与摘要。预训练语料重合仍未知。

## 新版运行与计分

[分通道状态机](../java/src/lab/WarningState.java)分别确认、释放和冷却，同窗最多一次提示，共享音乐降音。只有一类解除时另一类仍可保持降音。默认 0.20、一窗确认、低于阈值的 65% 持续 1.5 s 后解除、每类冷却 8 s。间断会清除未完成的连续证据与低分时长。后台等待和推理加上界面派发合计超过一跳的结果不驱动提醒。

室内对照可让音乐继续播放并将提示音量设为 0。请求仍计数，但不为静音提示打开输出或重置采集上下文。非零实际输出仍需防回声，屏蔽期间会漏检，结束后需重新收集 42998 帧。结束状态分别列出被屏蔽和重建上下文消耗的输入时长，不含等待下一个模型结果的时间。声卡写入不等于听见。

[事件计分器](../scripts/event_outcomes.py) 接收 `python scripts/event_outcomes.py session.json`。每份文件固定一个条件和一个观测阶段。下例只说明格式，不能用于研究结论。

```json
{
  "stage": "request", "condition": "fixture",
  "sessions": [{
    "sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "source_group": "fixture", "duration_ms": 2000, "review": "complete",
    "events": [{"target": "car_horn", "start_ms": 800, "end_ms": 1100}],
    "marks": [{"input_end_ms": 975, "at_ms": 1010}]
  }]
}
```

先盲标完整的 car_horn 和 siren 起止，保存不确定与不完整状态 uncertain、incomplete。没有目标的完整段使用空事件数组。时钟统一到录音起点。请求 request、调度 scheduled、实际声学输出 acoustic、按键 button 分开提交。前三者输入终点必须晚于事件开始且不晚于标记时刻。按键只需 at_ms。合并相交或相接的警告事件，一个标记至多匹配一次，分母包含漏检。延迟仅针对命中，同时报告漏检和未匹配次数。每小时标记次数只用完整双阴性段，无暴露则返回 null。此工具评价通用提醒，不能代替分类评价。各参与者分开计分，按来源和参与者配对汇总。

## 回归检查

Java 17 下编译 java/src/lab 的全部源码和 tests/java 下的 WarningPolicyTest、LivePolicyTest、WarningPreferencesTest、WarningStateSettingsTest、DetectionWindowBufferTest、WarningAudioFaultTest、DetectionCleanupFaultTest。测试时使用独立输出目录，后三种需要路径的测试（LivePolicyTest、WarningAudioFaultTest、DetectionCleanupFaultTest）依次传入项目根目录和临时 JSON 文件路径，根目录应有 .runtime 目录。

旧 LivePolicyTest 在原版通过 7 组检查，直接跑在新版时因断言第二种声音必须被共享冷却压掉而失败。保留原版提交和既有报告。新版将这一项改为必须提示另一类，并增加同类冷却内禁止重响和恰好 8 秒重新触发的检查。没有缩短 350 ms 回声保护或放松 42998 帧重建要求。

## 问卷的可复现核对

对日文 Google 表单的 UTF-8 CSV 在本地运行 `python scripts/survey_denominators.py 输入文件.csv`。仅输出汇总计数，不要将逐行表、自由文本或联系方式提交到仓库。该工具根据题号与题干片段核对列，可处理 Q15 后直接接 Q18 的表头。中文平台须先按原题核对选项与跳题规则，不可直接拼接。没有时间和平台去重依据时，不凭答案相同删除行。

- rows 是读入的非空回复行数，不能直接认定为独立人数。by_question 逐题列出已答与空白。先核对 Q2 是否使用耳机，再核对 Q11 的空白是否来自未使用者。空白、记不清和拒答均不可归为没有经历。
- Q11 问使用耳机期间事后发现未察觉或迟察觉，未限定交通、ANC 或险情。Q13 单独询问自觉可能导致碰撞或受伤的经历。Q10 是平时习惯，Q19 是自报事件发生时的设置，后者缺少同样设置下没有发生事件的暴露时长，不能据此计算 ANC 风险比。
- Q23 每行相同选项只计一次。各项使用本题已答行数为分母，列出多选、互斥冲突和未映射条目。不能将所有选项次数相加充当人数，也不能套用 Q11 分母。q11_and_q23_answered 才是两题共同有回答的行数。
- 只取得单个平台子集时，结果单独列示。无从确认其与正式发表样本的包含关系时，既不追加到总数，也不相减推算另一个平台的样本数。

### 三份资料分别能核到哪一步

| 资料 | 总行数或报告数 | Q11 有过 / 本题回答 | Q23 暂停、降音、选择性增强 / 本题回答 |
|---|---:|---:|---:|
| 日文表单回复，按选项复算 | 38 | 22 / 36 | 18、16、5 / 37 |
| 早期合并表，按存档汇总 | 196 | 75 / 165 | 104、82、47 / 194 |
| 最终海报，按已印数字 | 457 | 250 / 426 | 该海报未提供可核对的 Q23 分母 |

来源按标题与版本识别。原表为「イヤホン・ヘッドホンの使用と周囲の音への気づきに関する調査（回复）」。早期工作簿为「イヤホン調査_全196件_統合表とグラフ.xlsx」的概要与统计表。最终海报为 poster_1202_ja_final.pdf。仅保留汇总数字。原表和可识别个人的材料不入库。

日文表中 Q2 有 36 人使用、2 人不使用。两名不使用者的 Q11 都为空，36 名使用者都回答了 Q11。Q11 的 22 份“有”、10 份“没有”和 4 份“记不清”合计 36。Q11 和 Q23 都回答的只有 35 份，另有 2 份只答 Q23、1 份只答 Q11。Q23 中有 25 份多选，1 份存在未映射选项，未把它分配到任何指定功能。Q13 的 36 份回答里有 8 份自报险情，只有这 8 份填了 Q19。该子集不能反推出整体 ANC 效果。

早期合并表明列中文 158、日文 38，不能再加上日文表的 38 行。早期 Q2 不使用者为 31 人，196 − 165 = 31。最终海报 250 + 127 + 49 = 426，457 − 426 也等于 31。两处差额相同支持检查跳题，但不能证明是同一批人，也不能证明全部缺失原因。最终组的 58.7% 表示回答 Q11 者中自报曾未察觉或延迟察觉周围声音的比例，未单独限定交通警告音。不得把三个版本作独立样本比较、按时间推断风险上升或把 457 作为 Q11 的分母。

待逐行表可用后，若日文版和映射后的中文版已依来源记录排重并核对共同题意，再运行 `python scripts/survey_denominators.py 已核对的合并表.csv --reconcile-poster`。有差异时退出码为 1 并报告不一致字段。仅数值相符也不能证明样本身份。

## 仍需本人完成

1. 在室内固定手机位置、耳机型号、系统版本、输出路线和播放电平。分别记录无提示、仅降音、降音加低音量提示。用两路同一时钟采集参考声与耳机端声，测间隔、重复提示、静音和回声，保留失败及断流。不可在道路、骑行或驾车中测试。
2. 先冻结新来源和真实事件起止。优先比较 480 与 160 ms 步长，逐来源报告及时命中差、漏报和负时长上的警报频率，同时记录排队、掉窗、耗电。再决定是否投入分离。受试者研究先取得学校批准和所需同意，随机化条件，报告按键与主观干扰，不用软件延迟冒充反应时间。
3. 问卷仍需与发表版本对应的去标识化 457 份逐行表、原题及选项、平台、跳题规则、缺失和重复处理记录。核对 426 的分母及差额 31，核清多选与偏好题的基数。自报经历不能用于证明 ANC 因果效应。海报和问卷源文件没有随代码改动。
