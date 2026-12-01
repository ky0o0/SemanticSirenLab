> E130 r2 2026-12-01 17:46 JST：112/180训练原片（本轮新增20/40请求），验证/测试未取、真实训练0。67906486B/315.870505s，新20全PCM/原MD5等独立核对，旧92不重解码。只有源文件与公开主导标签核验，没有新模型准确率/现场事件真值；不提前部分拟合。音频仅本地，公开元数据及自制核查报告。详research/verification/us8k-transfer-data-e130/train-progress-112.json，历史结果不覆盖。

> E130 r2 2026-12-01 16:46 JST：92/180训练原片（本轮新增6）；验证/测试未取，真实训练0。54435118B/249.372007s，新6全PCM与原MD5核对，旧86不重解码；只公开元数据/自制核查，音频只本地。尚未类别配额完整，不提前拟合，不是新的模型准确率/现场独立录音证明。详research/verification/us8k-transfer-data-e130/train-progress-92.json，历史不覆盖。

> E130 r2 Dec1 15:53JST进度：86/180训练原片，本轮新增20，验证/测试未取、真实训练0。50416614B/229.477427s，6+14增量全解码/原MD5核对，旧66不重解码；类别配额尚不完整，不提前拟合，不是新模型准确率或86次独立录制的证明。只公开元数据/自制验证报告，原片留本地。详research/verification/us8k-transfer-data-e130/train-progress-86.json；72等历史阶段保留。

> E130 r2 Dec1 15:45JST进度：72/180训练原片，验证/测试未取、真实训练0。新增6全PCM/原MD5核对，合计40850456B/178.107427s，既有66不重解码。当前类别配额尚不完整，这不是模型准确率或现场样本独立性证明；不提前拟合。原片仅本地，公开元数据/自制验证报告，详research/verification/us8k-transfer-data-e130/train-progress-72.json，历史数字不覆盖。

> 2026-12-01 E130 r2：E130 r2累计66fsID/训练原WAV，15air_conditioner/30car_horn/15children_playing/6dog_bark。96kHz/2ch/PCM24/WAVEX的4s原片超过旧2MiB上限，未删候选，先修订8MiB后严格原MD5恢复；252源/角色/许可不变，原片/签名响应只本地，测试未取。

> 2026-12-01 D132／E130：E130按原限流恢复新增20、训练累计47fsID/原WAV共20303652B，解码片长合计94.102964s；15空调/30喇叭/2儿童主导标签，原MD5和全部类别/fold字段及PCM有限值复核通过。验证/测试音频0；来源ID不同不保证物理录制独立。原片/签名JSON不上传。

> 2026-12-01 E128–E131：E12816原WAV/16fsID完整MD5匹配、6782334B/33.456448s（60ms–4s），原44.1/48/96kHz单/双声道；标签非穷尽事件。E129已探索，不可作新确认集。E130另252来源角色已固定、实际27训练原WAV15878106B已核，余因429尊重限流等待，验证/测试未取；原音频/签名响应仅.runtime，public只方法/定位和自制统计。原非商业许可差异保留。

> E126/E127核官方推荐校验匹配的US8K元数据8732行，5个同ID跨fold/42已知登记ID；另保留8377行的自定义来源筛选候选视图，非原benchmark/新独立确认集。0音频/模型，详docs/US8K_E126_E127_ZH.md。

> E124只核4个元数据文件，无新音频：两pack父级线索、两Figshare CSV校验MD5。接受932/902数据行不是录音/来源数量，原始会话未核。详docs/SOURCE_GROUPS_E124_ZH.md；E123仍保留未评分。

> E123实际新增两份日本实地公开预览，CC0／CC BY-NC4，合计1056240B，仅本地。0模型评分／0听评／0确认标签，按作者保守分组；原3日本源及历史数据不动。来源／SHA／格式／限制见docs/JAPAN_CANDIDATES_E123_ZH.md。

> E121新审核材料为27已有来源／54条pending，0人工审核／0新确认源。来源隔离与公开许可候选核查见docs/REVIEW_E121_ZH.md；没有新增录音／训练／准确率。

## D111数字夹具不是录音数据集

research/data/capture-d111只保存生成PCM的标记计数、虚拟时钟与状态，不包含真实麦克风录音，也不增加警笛／喇叭独立录音数量。其Siren字段在仪器协议中显式表示marker_fraction，不得用于模型检出率。

> R98沿用R95核验过的2条日本预览：RutgerMuller613280（CC0，本地48kHz预览）与Trinity10170052（BY-NC3.0，仅非商业研究），本轮无新下载，原SHA／准备PCM再核验。加原168621共3条作者描述录音，不是36独立音源；无干净参考、人工事件审核或真实耳位双耳保证。许可链接见docs/JAPAN_ADAPTIVE_R98_ZH.md，音频及含音乐WAV不上传。

> R95重新核验3条日本录音作者页面与本地SHA、准备PCM；京都15.51s缓存精确对应168621公开预览，不是未知私人录音。许可和采样率母带/预览差异、未人工事件审核等限制见docs/JAPAN_ADAPTIVE_R95_ZH.md。原始音乐与合成WAV仍仅本地保存。

# v0.7 新默认城市场景

默认45秒人工混合由既有city/engine1/car_horn1/car_horn2来源构造，6/16/28/39秒四固定插入，在AI前冻结，不按高分筛选。来源/许可/音源SHA/成分SNR在research/data/city-n80；CC0城市源和ESC-50非商业及各片段许可继续遵守。旧13预设保留为14，原曲只本地不分发。四插入使用两个喇叭源，不当独立真实事件；听觉和精确事件标签未审核。

> P72：`config/preset-audio.json`登记13个已有预设来源、SHA、许可与人工混合组件；实际时长/声道/采样率见 `research/verification/presets-v062/catalog-audit.csv`。原始音频仍不进Git，单独本地非商业研究音源包供离线迁移。详见 docs/PRESETS_V062.md。

# v0.5检测数据声明

未下载新录音。使用原许可manifest的日本京都救护车、ESC警笛/汽车喇叭、雨/人群共5个来源。36种人工混合和5个源条件不是41个独立录音。GUI测试文件是ESC录音重复两次加静音，明确标人工时间序列；samples/detection-v05/manifest.json保存来源许可与SHA256。没有人工事件标签，不伪造率指标。方法见docs/DETECTION_EVALUATION_V05.md。音频不上传Git/源码包。

> v0.4 当前范围：仅Siren/Car Horn，铃/YAMNet正常流程已退役。 四天任务进行中，最新范围/状态见[samples/quality-v04/manifest.json](samples/quality-v04/manifest.json)。下方旧v0.3成绩/说明保留为历史，不代表本轮已重测。

# 研究数据集、来源与许可

## 2026-11-28扩充清单

当前为**49段实录、48个原始来源分组**，完整逐条记录在samples/dataset/manifest.json及CSV。新增3位作者的自行车铃、CC0吉他/打击乐循环、英国及美国警笛，以及ESC-50 fold2/fold5的喇叭、警笛、教堂钟、闹钟、吱响、引擎、风、雨。每条保留source_url、download_url、许可URL、原格式/帧数/时长及媒体SHA256；ESC逐片署名仍在ESC50-LICENSE.txt。实际预览格式可能不同于原录音母带。

恢复使用scripts/dataset.ps1 → restore_dataset.py，只取得缺失的注册媒体并按原SHA核验，拒绝接受被替换的音频。初始build_dataset.py与扩充脚本属于历史采集工具，不应用来重建当前49条清单。

726矩阵使用其中18个真实来源分组，不是全49段各跑726次。不同条件是人工混合/数字变换，合成探针单列；模拟声学不代表真实距离/车速/房间。49源基线使用各段开头最多5秒，28段清单未标交通警告声，但不等于28个已人工确认无目标样本。原录音含背景，未获得独立净警笛/喇叭参考，不伪造纯净分离指标。

来源分组防止同源片段跨阈值选择与测试，预训练数据重叠仍可能存在；作者描述和ESC主类别不等于人工区间核验。标签模板research/annotations-template.csv的present保持空、human_verified=False。所有音频默认不进入Git和交付ZIP；许可含BY-NC时仅用于相应非商业研究，不笼统声称全部可商用。

以下为**最初14条历史基线**，其来源/许可仍有效；当前数目以49条清单为准。

当前收集14段**公开真实录音/真实机械声音录音**，没有生成式AI录音。正式清单为`samples/dataset/manifest.json`及同名CSV，记录作者、页面、媒体URL、许可URL、实际下载文件SHA256、采样率、声道和时长。`research/tables/dataset.csv`是发表资料副本；下载脚本为`scripts/build_dataset.py`。

| ID | 内容 | 作者 / 来源 | 本地文件实际格式 | 许可与限制 |
|---|---|---|---|---|
| japan_kyoto | 京都经过的日本救护车 | [MrAuralization / 168621](https://freesound.org/people/MrAuralization/sounds/168621/) | HQ MP3预览，44.1kHz，双声道，15.51秒 | CC BY4.0；保留作者署名、链接和派生处理说明 |
| japan_kyoto2 | 京都日本救护车警笛 | [Trinity101 / 70052](https://freesound.org/people/Trinity101/sounds/70052/) | HQ MP3预览，44.1kHz，双声道，10.03秒 | CC BY-NC3.0；仅非商业研究使用并署名 |
| japan_chiba | 千叶松户的警笛场景片段 | [RutgerMuller / 613280](https://freesound.org/people/RutgerMuller/sounds/613280/) | HQ MP3预览，48kHz，双声道，22.03秒 | CC0；作者称原录音96kHz/Zoom H2n MS；**下载预览实际48kHz**。开头警笛截断，不能当完整独立救护车事件 |
| esc_siren | 一般紧急车辆警笛，国家不确定 | radiopassiveboy，经[ESC-50](https://github.com/karolpiczak/ESC-50)整理，5-150409-A-42 | WAV，44.1kHz，单声道，5秒 | 原片CC0；ESC-50整体CC BY-NC3.0 |
| rain | 雨声负对照 | cognito perceptu / ESC-50 1-17367-A-10 | WAV，44.1kHz，单声道，5秒 | 原片CC0；ESC-10子集CC BY3.0 |
| bicycle_bell | 自行车铃 | [nolan.creative / 789743](https://freesound.org/people/nolan.creative/sounds/789743/) | HQ MP3预览，44.1kHz，双声道，5.53秒 | CC0 |
| crowd | 走动人群交谈 | [nincamindza07 / 845919](https://freesound.org/people/nincamindza07/sounds/845919/) | HQ MP3预览，48kHz，双声道，12.82秒 | CC0；公开于2026年，但来源独立性仍需核实 |
| city | 城市交通与刹车声 | [craigsmith / 479562](https://freesound.org/people/craigsmith/sounds/479562/) | HQ MP3预览，48kHz，单声道，29.47秒 | CC0，历史录音转录；可能含其他远处声音，**不作为已确认无警笛负样本** |
| car_horn1/2 | 汽车喇叭 | ESC-50 1-17124-A-43、1-19026-A-43 | WAV，各44.1kHz单声道5秒 | ESC-50整体CC BY-NC3.0及原片许可；作者完整条目在manifest和ESC50-LICENSE.txt |
| engine1/2 | 发动机 | ESC-50 1-18527-A/B-44 | WAV，各44.1kHz单声道5秒 | 同上；同一原录音两个片段，不算独立来源 |
| wind1/2 | 风声 | ESC-50 1-137296-A-16、1-29532-A-16 | WAV，各44.1kHz单声道5秒 | 同上 |

许可证文本/链接：[CC BY4.0](https://creativecommons.org/licenses/by/4.0/)、[CC BY-NC3.0](https://creativecommons.org/licenses/by-nc/3.0/)、[CC BY3.0](https://creativecommons.org/licenses/by/3.0/)、[CC0](https://creativecommons.org/publicdomain/zero/1.0/)。ESC数据集完整署名文件保留在`samples/ESC50-LICENSE.txt`。日本录音及其派生混合/模型输出继续注明原作者和适用许可；素材不意味着原作者认可本App。迁移包不是对音频的重新授权。

## 实验标签的边界

类别与“有/无目标”首先来自作者描述/数据集标签，不是本轮盲听结论；manifest的`manually_audited_target_presence`保持null。不把这些字段当人工已核实的检出结果。立体声/Zoom MS不等同耳位真实双耳。本轮没有可靠的真实耳位双耳警笛对照，也没有独立、对齐、纯净警笛参考。

ESC-50来自原研究使用的数据源；fold1按论文分割方式可能进入训练，fold5按论文属于测试，但不能排除其他数据源中的同源片段。因此样本量、来源重叠和有损压缩限制必须随图表一起披露，不宣称已验证全面泛化。

## 人工混合数据

脚本`backend/study.py`把4条目标录音轨各截取前5秒，与雨、风、发动机、人群、城市5种背景分别按-10/-5/0/5/10/20dB的**已知录音轨SNR**相加，共120组。若峰值会过大，对两轨共同缩放，保持相对SNR。保存input、output、source_component、added_background及逐块CSV/summary。

目标轨本身含实录环境背景；城市背景可能含未标注事件。因此这里的参考SI-SDR、SNR改善和线性投影增益，只衡量对**指定录音轨**的数值恢复，不是对纯净日本警笛的客观分离质量。干净警笛指标字段保持null。不能把这些人工混合称为道路实录，也不能由它们计算可靠道路检出率。
# v0.5.3 新增独立清单

新语料88个5秒真实片段/77来源ID组，65组未用于旧项目；旧清单未覆盖。许可仅CC0/BY/BY-NC，7个Sampling+目标条目排除，原录音只留本地。类别元数据不是人工事件边界，候选背景也未证明完全无目标。详情和复现方式见[DATASET_V053](docs/DATASET_V053.md)。75片段/65新来源组的750窗对照已在读取模型分数前冻结，完成后另列结果，不把协议当成绩。


## E117/E118新域录音

Li等人URTSEDv1.0，DOI10.5281/zenodo.23993609，官方CC BY-NC4.0；9310元数据校验、527站点日期分组核查完成。仅按预先规则收集原train的24段实录／24站点日期组／240秒，48kHz mono PCM16，HN/AL/NB/CN/SL/LV各4段。音频仅.runtime，来源SHA／CRC及许可清单在research/data/dataset-audit-e118/sources.json。HN／AL不是精确两目标事件真值，其余类别也未核实无目标；无新AI成绩、不计作日本录音，原站点LAeq不是本项目耳内校准值。详docs/DATASET_E118_ZH.md。


E119使用E118原24 train来源，不新增或重复计作1176实录；HN/AL等原主导标签保持。统一离线gain0.880225，输入48k先裁剪再重采样；源音频未改，LAeq不是设备校准。完整输入／模型向量仅.runtime，公开标量CSV及全部24源分数图。E120仅旧2来源的16只读配置，不是新录音。
