# 研究数据集、来源与许可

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
