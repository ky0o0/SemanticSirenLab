# E117：扩充前先核查标签与来源

E115测试失败后，优先调查独立背景及地域外数据，不继续针对原13段测试集调参数。本阶段只下载并核对URTSED官方meta.csv，没有下载新的音频，没有训练或模型推理。

[URTSED官方记录](https://zenodo.org/records/23993609)／[官方README](https://zenodo.org/records/23993609/files/README.md?download=1)标注CC BY-NC4.0。Li等人2026年的数据提供9310段中国道路10秒片段，原划分6400训练／800验证／800测试／1310跨城市保留集；实际CSV核对一致。MD5与发布值fdd6a5bac65c88aac7bfec0aa57cea52一致，SHA256及汇总保存在research/data/dataset-audit-e117/summary.json。

实际检查527个“站点＋日期”组，没有跨split冲突。开发集来自S2/S3，holdout仅S1。未来应保持原划分和站点日期分组，不把同一连续环境切片随机混在训练和测试中。当前未进行任何holdout模型评估。

重要标签限制：HN是“喇叭及警告信号”，AL是“类似警报的声音”，两者不能自动分别映射成纯CarHorn／Siren真值。单个主导类别也不保证没有重叠目标声。这里不能直接生成事件误报率、漏报率或起止延迟。数据来自中国，不冒称日本救护车；站点LAeq是该研究的原始环境测量，不是本项目耳机校准值。

它有潜在的新域研究价值，但音频总包约3.8GB，且标签仍需映射审核。本轮没有为增加样本数量而整包下载。后续先设计有界的原划分子集／元数据检查与多标签审核方案，再决定是否下载和推理；下载后的原音频继续仅本地。

另查[UrbanSound8K官方说明](https://urbansounddataset.weebly.com/urbansound8k.html)：有Freesound原始ID、10个预设fold及可变采样率／声道，可用于研究喇叭与街道背景；若开展，需要与已有ESC的原Freesound ID去重，保持官方10折，不能用单次小拆分宣称超越文献。许可按[作者官方条件](https://urbansounddataset.weebly.com/)CC BY-NC3.0处理，不采用第三方镜像误标的MIT／CC BY。尚未下载。

日本专项候选[Regional Siren Classification作者仓库](https://github.com/jakobabesser/regional_siren_classification_dataset)提供含日本在内的国别／车辆类别及YouTube时间段，但作者明确因版权限制不提供音频。因此这里只保留文献线索，不下载或上传这些视频片段，也不假定元数据许可覆盖原视频音频。既有三个日本来源研究继续保留，不能用这个线索冒充已扩充的日本录音数据集。

下一优先：独立真实交通背景与合法日本救护车来源／可核验事件标注；随后才做新确认集上的embedding迁移或有限微调。设备、真实播放、声学延迟及人耳仍待本人，绝不将文件实验作为硬件验收。
