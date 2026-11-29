# 从一次45秒模拟理解Java与Python

本页延续现有学习资料，按实际数据经过的顺序阅读代码。开始前打开 `docs/HEARING_SIMULATION_V070_ZH.md`，知道哪些数字是假设、哪些来自模型及实际文件。

## 1. Java负责用户操作和时间

`DetectionWindow.java` 中“开始完整模拟”调用 `startSimulation()`。如果已有当前结果，就从头播放；否则 `generateComparison(true)` 把工作交给单独的执行线程。Swing 的界面线程继续处理窗口和按钮，避免模型计算让界面卡住。

可以把界面线程想成接待员、后台线程想成工作台。后台完成后用 `SwingUtilities.invokeLater` 把结果交回接待员。不要在工作台线程直接改按钮，也不要让接待员等待长推理。

`SimulationRender.run()` 向 Python 模型发送真实环境窗，保存 `scores.csv`。每行有上下文结束帧、结果可用帧、两个分数、模型时间等。44,100帧是1秒双声道音频：一帧同时含左右两个样本，不能再把帧数除以两个声道。

`WarningState` 不是AI模型。它根据真实分数、阈值、连续确认、保持与冷却规则决定何时提示和降音乐。分数过阈值不一定立刻提示，例如连续两窗确认尚未满足时只保留候选状态。

## 2. 为什么保存逐样本增益

`SimulationRender.mix()` 逐样本计算音乐增益，并保存 `gain.f32be`。这里 f32 是32位浮点数，be 是大端字节顺序；Python 必须用 `dtype='>f4'` 读取，读错字节顺序会得到错误数字。保存这个数组可以让第二阶段准确使用同一条降音／恢复曲线，而不是另写一个近似状态机。

新输出长度就是 `realFrames`。45秒乘44,100得到1,984,500帧。更长的音乐只取前面相应片段，更短的音乐循环填足；提示音和恢复过程也不能擅自把结果延长。这是用户操作规则，不是改变模型。

## 3. Python负责数字声音对照

`HearingRun.calculate()` 启动 `backend/hearing_simulation.py`，传入刚保存的真实控制和音源。Python先校验SHA，确认没有把另一段音频的分数套过来。

`pressure()` 将数字波形按RMS比例赋予假设压力，`filter_design()` 把公开频率增益变成滤波器，`apply()` 计算离线残余环境。`render()` 同步合成五种模式，然后用同一个缩放系数保存WAV。如果每个文件分别归一化到相同峰值，安静的ANC模式也会被自动放大，比较就失去意义。

实际声压波形要先相加，再求RMS和对数。两个同相且相同的波形相加，幅度变两倍，增加约6.02 dB；两个互不相关且等能量的声音能量相加才约增加3.01 dB。把两个60 dB直接加成120 dB是错误的。

## 4. 两张图为什么能一起动

`HearingTimeAxis.java` 只有一套“帧→像素”和“像素→帧”换算。上图 `HearingView` 和下图 `SavedScorePlot` 使用相同总帧数、左右边距。拖任何图都调用同一个播放器的 `seek(frame)`，再用该播放器位置刷新两个游标。

`SavedScorePlot` 读取本次保存的阈值，不能拿今天新改的阈值冒充昨天实验时的阈值。没有实际分数的区间留空，是告诉读者“没有观测”，不是“模型输出0”。

## 5. Mute与Test Mode是两件事

最新版本默认允许播放，但载入文件不会自动播放。“静音”选择决定 `WarningAudio.armed()`；三个文件播放器都读取这个状态。`lab.testMode` 只隔离开发设置，不再禁止声音。自动检查想安静运行时主动选初始Mute，之后仍可由人切换。

Java软件代理测试用一个只接收字节的假输出接口检查音量与异常，不把假数据当真实模型或硬件实验。实际GUI验证则检查真实窗口与操作；即使播放器没有报错，也不能因此声称人已经听清或测得耳内分贝。

## 6. 推荐阅读与修改顺序

先读 `DetectionWindow.startSimulation` → `SimulationRender.run/mix` → `WarningState` → `HearingRun.calculate` → Python `render` → `HearingView`／`SavedScorePlot`。查变量时只追这一条路径，不必一次读完整项目。

学习时可以先在副本里改变图表颜色或说明文字，观察结果；涉及增益、时间单位、字节顺序或状态机时，先写下预期，再运行对应的 `TestOutputModes.cmd` 或 `TestSynchronizedCharts.cmd`。模型实验与真实硬件测试更重，应在相关功能变化时选择，避免每改一行就重复推理。
