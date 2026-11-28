# v0.4 质量调查方法

正常流程只保留警笛与汽车喇叭；v0.3铃/YAMNet实现和数据保留。

## 固定评价口径

`backend/quality_metrics.py`按每声道去均值SI-SDR取平均；主结果不搜索偏移、不自动校正增益。另报SNR、双源最小二乘投影增益、输出能量比。SI-SDR对整体增益不敏感，声音大幅削弱仍可能得到较高SI-SDR，须一起看增益和SNR。零参考/零输出/精确无限值用null。数学单测用正交且已知能量噪声推导20dB答案，并对照旧study.py逐值公式。

SI-SDRi=输出SI-SDR−输入SI-SDR。输入很干净时改善空间小，固定失真上限可让高SNR改善为负；这不是改评价标准的理由。`reference-bias.csv`固定同一输入和模型输出，只改变参考污染，单独检验污染因素；这是人工生成数学控制，不是真实救护车。

## 官方路径与App对照

直接调用固定官方`Net.forward`，对照App适配器416/832/1664块`predict`。float32输入、标签、权重和初始状态相同。保存最大/RMS误差、±441帧相关峰诊断；主分数不平移。预先固定容差1e-4，失败保留。

这是原始网络forward对照，不是完整官方数据集eval CLI重跑，后者需要原数据/模拟器及训练依赖。[官方Evaluation](https://github.com/vb000/SemanticHearing#evaluation)，固定源码`vendor/SemanticHearing/src/training/dcc_tf_binaural.py::Net.forward/predict`。源码AST节点原样加载和哈希核验，未重新实现网络。

进一步区分原始forward按L=32补尾与App按块补尾的边界约定。若只在末尾有差异，仍保留未通过的主对照，再增加显式相同边界输入的独立对照；不能偷偷裁掉失败区域。Java PCM/IPC还需单独逐样本核验，Python一致不代表整个声卡链路已经证实。

## 音源与试听

旧49条清单不变。`samples/quality-v04/manifest.json`新增 [Car horn short](https://freesound.org/people/spurioustransients/sounds/534926/)（作者自述自己录制、独立喇叭，CC0）及 [Police Siren Yelp](https://freesound.org/people/MultiMax2121/sounds/156868/)（CC0编辑效果音，物理录制来源未证实）。公开压缩预览不等于原始WAV。二者未听审，不认证为净自然真值；后者也不算日本实录。未下载许可冲突的派生警笛。

日本优先使用既有京都等有出处实录，但整条含环境声，只能评价“录音组件恢复”。固定先取前3秒，不按模型结果挑段。程序化双频/谐波探针有精确波形真值，但属于合成控制，不能代表真实车或国家总体。

`experiments/quality-audit-v04/<source>/`保留原始参考、官方/App输出及-10/0/20dB的reference/added_background/mixture/output FLOAT WAV，之后供本人低音量试听。没有为试听单独归一化，公共安全缩放保存在CSV。无人值守不播放。音频仅本机保留，不随Git备份；跨机使用下载脚本复现。

## 原因判断门槛

先检查原始浮点对照、PCM/重采样/边界，再比较净控制和带背景参考。若官方也压低喇叭，只能排除所测路径的适配器因素，不能排除所有App错误。双耳训练域、距离/频谱、事件长度和目标数要分别控制。无净自然参考/真双耳/独立人工标签，不写准确率、误报率或听觉改善。

官方训练峰值>1时共同缩放混合与目标，见`src/training/datasets/curated_binaural_augrir.py:138`；不是每条强制RMS归一化。不擅自加AGC/输出补偿掩盖遗漏。
