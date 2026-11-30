# 公开备份范围与来源说明

2026-12-01 JST本人明确告知仓库已公开。只向ky0o0/SemanticSirenLab既有筛选快照分支普通推送，保持原本地历史，不强推／不修改仓库可见性。每次上传前检查准确提交树的隐私、凭证与禁止资产；配置在config/publication-policy.json。

允许范围为项目源码、安装／启动／测试脚本、非敏感数字实验数据、自绘图、研究说明和审阅过的项目窗口截图。原音频、默认音乐、AI权重、训练检查点、venv、私有运行缓存、账号凭证和私人路径不发布。错误原日志可仅本地保留，公开副本须脱敏并说明；不得把脱敏当作成功试验。

来源审查不将整个仓库重新授予统一许可：

- Semantic Hearing保留源码：固定官方提交07e9786c7a741f0a7c722dcde66a2679ca068c50，MIT，版权Bandhav Veluri；补入官方许可证vendor/licenses/SemanticHearing-LICENSE.txt。[官方原件](https://github.com/vb000/SemanticHearing/blob/07e9786c7a741f0a7c722dcde66a2679ca068c50/LICENSE)。39.pt权重不发布。
- TensorFlow Model Garden的YAMNet源码：保留原文件版权头及Apache-2.0文本vendor/licenses/TensorFlow-YAMNet-LICENSE.txt；版本／源码SHA在vendor/yamnet-manifest.json。[官方许可](https://github.com/tensorflow/models/blob/master/LICENSE)。原HDF5／导出模型不发布。
- SpeechBrain与FlatLaf保留各自已有LICENSE，版本与SHA见vendor清单。项目公开不改变这些许可。
- 音频来源、作者公开署名和各片段许可见DATASET.md及来源清单；CC0／CC BY／BY-NC等不能混同。元数据与受控研究数字结果不意味着授权别人再分发原音频；当地默认音乐及匿名试听WAV不在Git。
- EfficientAT与后续训练为独立研究，原版对照保留；外部源码先核对许可。训练／验证／测试按原始来源隔离。新权重／检查点和来源许可不明资产仅留本地，不因仓库公开而上传。在线实验跟踪不自动开启。

自动检查能识别常见禁用文件、凭证和本机路径，不能替代对每段第三方音频、模型卡和截图内容的审阅。源码公开可见不自动改变各来源权利；未确认的内容继续只留本地。旧文档的“私有”描述按当时历史理解，当前状态以GitHub与BACKUP_STATUS为准。


新增EfficientAT固定a425fdce92572e602a1d5634799bd9f1f2efa806，官方MIT文本见vendor/licenses/EfficientAT-LICENSE.txt；官方源码与权重仅.runtime，未分发。E115原始／安全训练检查点都不发布；公开失败、分割及标量贡献数据，不能将代码许可概括为外部训练数据权利。URTSED原FLAC及全量meta.csv只本地，公开选定来源许可与数字汇总，保留Li等人2026署名与DOI。
