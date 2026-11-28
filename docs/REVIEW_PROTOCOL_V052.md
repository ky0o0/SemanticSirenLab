# 先审标签，再计算检出指标

目前本人不能试听，全部新审核表保持空白。`research/model-options-v052/presence-review-blank.csv`只填来源ID、来源组和哈希，没有用作者描述、模型高分或文件名猜测真值。暂不产生任何新的真实录音检出率、误报率或漏报率。

后续本人在室内低音量审核时，先隐藏模型分数，完整试听原录音，而不是AI输出。对Siren与Car Horn分别填写0/1；不确定就保留空白，不能把未知填成0。填写实际完整覆盖秒数、匿名审核者代码、方法`independent_full_clip_listening`。代码只能核实这些记录是否完整，不能替代本人实际审核，也不能认证听觉判断必然正确。

先按原Freesound来源组划分development/calibration/test；同来源的两个截取片段不能分进调参和测试两边。确定规则后才读取测试结果。默认0.35/连续两窗仍是工程初值，不能用同批test成绩反复调好后再当独立检验。模型训练数据与公开录音可能重叠，这里无法证明测试录音未见于训练。

`scripts/review_detection_labels.py`只接受完成的官方运行时对照study，核实每条来源和当前录音SHA、来源表、完整精确窗口网格，再使用被审核且分配test的原录音。任何空标签、来源跨split、局部试听或缺失结果都会阻止相应检验。不会拿人工SNR混合条件来扩充独立真实录音数。

计算单位是原录音的“是否出现至少一次目标”，规则是完整score序列中至少两个相邻窗过阈值。这是简单存在性基线，不包含Live迟滞/冷却/提示事件，不用于声学响应研究。对每类分别列TP、FP、TN、FN，recall=TP/(TP+FN)，漏检比例=FN/(TP+FN)，负录音误报比例=FP/(FP+TN)，precision=TP/(TP+FP)。分母为0时写null，不填0或100%。同时报告录音数和来源组数，不计算虚假的独立窗口置信区间。

负录音误报比例不是“每小时误报次数”。存在性也不提供事件边界、短声遗漏的精确时间、真实声学延迟、音乐duck响应或道路安全效能。若研究这些问题，需要另行盲审事件起止、规定事件匹配容差，并记录因果音频/GUI/设备时钟；当前不适用。

示例（本人完成审核后运行，当前空表会拒绝计算）：

```powershell
.venv/Scripts/python.exe scripts/review_detection_labels.py --reviews research/model-options-v052/presence-review-blank.csv --study experiments/mobile-yamnet-v052 --runtime keras --out experiments/reviewed-test-keras.json
```

6项自动回归仅使用手工构造的数字，验证混淆计数、未知标签拒绝、来源泄漏拒绝、来源/覆盖不符拒绝、缺失/乱序窗拒绝和连续确认。它们是评价程序的单元测试，绝不是6项真实识别实验，更不是人工听评。
