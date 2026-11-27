# 实验录音来源与署名

下载日期：2026-11-27。录音仅用于本地室内研究。文件 SHA256 固定在 `scripts/download-samples.ps1`，实验 JSON 另记录实际输入哈希。

| 本地文件 | 原始作者与来源 | 许可/处理 | 研究限制 |
|---|---|---|---|
| japanese-ambulance-preview.mp3 | **Japanese Ambulance — MrAuralization**，2012-10-28，[Freesound 168621](https://freesound.org/people/MrAuralization/sounds/168621/) | 页面标为 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。下载公开 HQ MP3 预览，没有登录下载原始 WAV。实验中解码为 float WAV，另生成单声道平均后复制版本。保留作者署名与来源。 | 作者称京都实录；44.1kHz，15.51秒，Zoom H1立体声；不是已核实的耳位双耳录音。预览有损压缩，单个样本，含原场景背景；未证实独立于模型训练数据。 |
| esc50-siren.wav | radiopassiveboy，Freesound 150409，经 Karol J. Piczak 的 [ESC-50](https://github.com/karolpiczak/ESC-50) 整理为 5-150409-A-42.wav | 原片署名条目标注 CC0；数据集整体 CC BY-NC 3.0，保留 [ESC50-LICENSE.txt](ESC50-LICENSE.txt)。 | 5秒单声道真实现场录音；不确定国家，不当作日本救护车验证；可能与原模型训练集重叠。 |
| esc50-rain.wav | cognito perceptu，Freesound 17367，经 ESC-50 整理为 1-17367-A-10.wav | 原片 CC0；ESC-10子集 CC BY 3.0，完整细节见上述许可。 | 5秒单声道雨声，作为无目标/背景控制；不能由低输出 RMS 推断误报率为零。 |

引用：Karol J. Piczak, *ESC: Dataset for Environmental Sound Classification*, ACM Multimedia 2015。日本录音派生输出继续注明 MrAuralization、原页面及 CC BY 4.0；这些派生文件不表示原作者认可本项目。

麦克风实时模式不保存录音。离线文件实验会主动保存选定文件的输入和输出，以便重现实验。
