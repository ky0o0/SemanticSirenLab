# 用这个项目学习Java（面向初学者）

这个项目有两种语言：Java负责桌面界面、设备与进程通信；Python负责官方AI模型。无需先理解神经网络公式，也能读懂数据怎样安全地流过软件。建议按以下顺序阅读，所有路径相对项目根目录。

## 1. 从main进入程序

java/src/lab/Main.java中的`public static void main(String[] args)`是入口。命令行参数如`--devices`走设备枚举；普通启动才创建窗口。`Path`组合项目目录，避免把开发电脑的用户路径写死。JDK25编译使用`--release 17`，限制语言和标准API到Java17；class major应为61。

运行`Setup.cmd`、`Check.cmd`、`Start.cmd`。这些脚本仅管理项目内环境。不要用修改FRC的JAVA_HOME来解决本项目依赖。环境是可以重建的工具，不是源码，迁移时不复制venv。

## 2. 对象、字段与方法

`new AudioEngine(root, listener)`创建一个音频引擎对象。字段保存这个对象的状态，例如运行标志；方法是对它的操作，例如`start`、`setAi`和`close`。`private`限制外部随意改字段，降低状态不一致的风险。

`record Metrics(...)`是一组只读测量值。把“数值是什么”与“怎样显示它”分开，就不会为了界面好看随便补0。没有测到的声学端到端延迟在JSON中是null；0毫秒是一个有意义的实测断言，不能混用。

## 3. Swing与事件线程

Swing组件如JButton、JComboBox、JPanel组成窗口。BorderLayout分配侧栏与中央图区，滚动容器让窄窗口也能访问控制项。按钮的ActionListener只做轻量操作，然后交给后台任务。

Swing事件线程（EDT）负责重绘和点击。若在EDT加载模型，窗口会看起来卡死。因此文件任务由ProcessTask的执行器运行，音频由AudioEngine线程运行；结果通过`SwingUtilities.invokeLater`回到EDT。不要从后台线程直接改标签和表格。

练习：找到TestPanel中运行AI的按钮，再沿着`runAi → execute → ProcessTask.run → finished`阅读。注意成功回调只有退出码0才读取结果，异常和取消不会被写成“成功”。

## 4. 三类声音为什么不共用一个“置信度”

TargetControls收集用户选择。警笛、喇叭对应Semantic Hearing已有20维标签中的16和4；输入波形加类别条件，输出仍是波形。模型不返回“警笛概率”。

铃声不在其类别表中。BellBackend启动另一个YAMNet分类进程，取得原始分类分数。分类没有分离波形，所以铃独选时Test禁用结果音频的保存/试听。把分数、波形、通知分别建模，可以防止界面把三者混为一谈。

## 5. PCM、采样率和音频块

44.1kHz表示每秒44100帧，每帧含左右声道。16bit PCM每声道2字节，立体声每帧4字节。832帧的音频时长是`832/44100 = 18.866ms`。模型还需要32帧前看，不能把一次推理8ms当作整个系统8ms。

AudioEngine.decodeInto将小端PCM字节转换为浮点幅度；encodeInto做相反转换。麦克风只有单声道时复制成两个声道，是格式适配，不会产生两耳空间信息。文件重采样由Python处理；硬件是否支持某种格式必须实际检查。

## 6. Java怎样和Python讲话

Backend使用ProcessBuilder创建自己的Python子进程。DataOutputStream/DataInputStream收发有长度约定的二进制消息；控制整数为大端，PCM浮点区为小端，双方必须完全一致。每次请求带序号，返回序号不一致就报错，不能把旧音频当成本次输出。

SH02协议保留普通提取、重置、结束，并扩展目标掩码、独立分量及策略切换。独立模式返回真实siren/horn分量；联合模式只返回一条混合提取波形。循环复用ByteBuffer和输入数组，减少每个音频块的分配及JSON编码成本。CSV适合保存研究结果，不适合高频传完整音频。

## 7. 为什么流式状态不能每块重置

神经网络需要过去的声音上下文。Extractor维护官方流式状态，当前块得到新输出后把新状态传给下一块。每块reset会丢失连续性；换目标、换策略或重新打开AI时则应重置，避免旧条件的历史污染新条件。

独立提取的两条流共享只读模型权重，但缓冲状态必须独立。可以类比两个人共用一本公式书，却各写各的草稿。`tests/test_targets.py`验证共享权重、独立缓冲、目标切换及不同应用块大小数值一致。

## 8. 多线程与有界队列

LivePanel用AtomicReference保存最新的同步输入/输出快照，界面约10Hz读取，不必为每个音频块绘图。整组快照来自同一次回调，防止“左图是新输入、右图是旧输出”。

BellBackend用容量1的待处理窗口队列，只保留最新待分类窗口；若跟不上，就记录实际跳过数。静默丢弃而不统计会使研究数据失真。它的975ms上下文与480ms步进独立于提取块，不能把两者的频率混为一谈。

`volatile`使线程能看到更新后的字段，`AtomicBoolean`用于不可分割地切换运行状态，`synchronized`保护一组需要一致改变的资源。它们用途不同，不能给所有变量加volatile就宣称没有竞争。停止期间的异步模型加载还要再次检查引擎是否在运行，避免“关闭后又发布一个新模型进程”。

## 9. 资源为什么必须close

麦克风、扬声器、流、后台线程和Python进程都需要生命周期管理。`try (Backend backend = ...)`会在离开代码块时自动close，即使抛出异常。Windows的venv可能经过一个启动器再产生实际Python进程，只杀父PID可能留下子进程；本项目关闭自己创建的整棵进程树。

Watchdog监测启动和请求时限。异常时先关闭音频输出，再显示错误。恢复由用户明确Restart或重新运行任务触发，不无限重启模型。ModuleTest用自有进程故障和许可文件验证清理、取消、重启与热切换，不操作实体音频。

## 10. 怎样读真实研究结果

先看样本来源、参考类型、输入格式及实验版本，再看均值、P50/P95/P99/最大值。RTF是处理时间除以对应音频时长，小于1才有平均实时余量，但仍可能遇到尾延迟和队列超限。CPU单核100%可以大于100%，与整机占用百分比不同；内存RSS也不是Java堆。

源录音包含背景时，录音轨SI-SDRi不等于纯净警笛分离质量。总输出能量也不等于目标被成功保留。检出率需要事件标签、阈值、正负样本及明确分母；本项目没有证据的字段留空。

## 11. 推荐阅读和修改顺序

1. Main、TargetControls、Ui：入口、用户选择、语言和主题。
2. TestPanel、ExperimentPanel、ProcessTask：文件任务与配置。
3. AudioEngine、AudioDsp、SessionLog：采集、受控输出、测量日志。
4. Backend、BellBackend：协议、窗口、超时和进程所有权。
5. Python model.py、worker.py、experiment_config.py：官方模型适配与复现。
6. LifecycleTest、ModuleTest、tests目录：如何用证据检查上述行为。

适合练习的修改是增加一个有真实来源的表格列或翻译，运行Test.cmd和布局回归，再检查Git diff。不要把随机波形做成实时数据，不要用改变模型权重绕过失败，不要在无人值守时开启麦克风或试听。
