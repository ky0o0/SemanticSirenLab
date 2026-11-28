# 可验证判定规则与人工标签门槛

尚无经过独立核验的事件标签，因此当前分类Precision、Recall、F1、FPR、FNR为未验证。source/ESC作者类别用于选样与描述，不自动填成逐时段真值。输出RMS只用于筛查；Semantic Hearing没有分类概率。下述规则与工具是后续评价方案，不是已完成的准确率结果。

1. 使用research/annotations-template.csv。每段按实际first5s区间逐类标记present=0/1，记下标注者与统一label_protocol版本。仅在本人室内控制音量、试听及许可允许时核验；本轮无人值守不试听。最好两人独立标注、分歧仲裁，保留原始标注和不确定原因。不确定行保持human_verified=False。
2. 保留原始source_group及SHA，不能把同一录音的片段分到两边。模板按全项目同一来源SHA规则分parameter_selection/held_out；音源更换后重新固定清单，不能看测试成绩再调划分。
3. 当前可选判定是每个已标注区间内完整975ms YAMNet窗口的最大原始类别分数达到阈值。不同长度影响最大值分布，先统一区间长度；短于窗口的填充单独报告，不混在完整窗结果中。把相应已保存窗口分数按interval_id写入score，不把分数视为概率。
4. backend/evaluate_labels.py只允许human_verified行进入统计，拒绝来源跨划分、重复区间、非有限分数和缺少标注协议。每类在两边都要有正负样本。阈值只在parameter_selection上最大化F1；同分时优先更少FP、再更高阈值，之后固定用于held_out。
5. `python backend/evaluate_labels.py --labels verified.csv --output new-evaluation.json`。未定义的分母保持null，不补0。报告TP/FP/FN/TN及来源数，区间有相关性时用按来源分组的置信区间；样本过少不要强调显著性。

这个阈值只能判断此模型分数在给定标注区间上的分类表现，不能证明提取质量、原始铃声分离或道路安全。若研究Semantic Hearing能量判定，应使用独立协议、能量阈值选择集及可核验目标存在标签，和YAMNet的分类实验分别报告。

自然目标出现/消失的响应时刻还需要时间标注与同步输入。矩阵中的总输出能量代理可能被背景触发，不能直接转换成目标反应时间。没有标签时不画检出率或误报率曲线。
