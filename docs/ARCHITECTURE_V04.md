# v0.4 数据流与研究边界

```mermaid
flowchart LR
  File[许可音频文件] --> Decode[验证 / 重采样 / 声道映射]
  Mic[本人启动的电脑麦克风] --> Decode
  Decode --> Java[Java AudioEngine / Backend]
  Java -->|本地二进制IPC| Worker[Python worker]
  Worker --> Weight[固定官方39.pt CPU]
  Weight --> State[连续状态 / 单目标或双目标]
  State -->|数值波形与计时| Java
  Java --> Plot[真实波形 / 频谱 / 瀑布]
  Java --> Mute[默认静音 / 增益上限 / 立即停止]
  Mute --> Headphone[仅本人启用的耳机]
  File --> Experiment[Experiment文件研究]
  Experiment --> CSV[真实CSV / 参考范围 / 原始失败]
  CSV --> Results[Results与研究图表]
```

无人值守只走文件分支，不打开Mic或Headphone。YAMNet、TensorFlow、铃识别已从正常运行/安装/测试/批量实验入口移除；历史源与结果仍保存。Results仍可读历史研究，不能把历史铃分数当成当前模型能力。

```mermaid
flowchart TD
  Same[同一输入与标签 / 固定39.pt] --> Direct[官方Net.forward]
  Same --> Adapter[App逐块predict]
  Direct --> Raw[保留原始补尾差异]
  Adapter --> Raw
  Raw --> Endpoint[新增相同补尾控制 / 原失败不改]
  Same --> PCM[Java PCM16解码]
  PCM --> IPC[实际Java后端IPC]
  IPC --> Match[对照同一PCM数值的Python与官方输出]
  Endpoint --> Limits[只验证所测软件数值链]
  Match --> Limits
  Limits --> Pending[真实声卡 / 耳机 / 听评仍未验证]
```

权重只加载到CPU；独立双目标共享只读模型，各有标签、输入缓冲和缓存；不训练。默认只读检查不打开设备。数据发布只含脱敏CSV/JSON/图表/截图；WAV和模型不随Git或源码ZIP分发。截图只截实际窗口，日志的显示路径替换为占位符，原始实验文件保持原值。

研究脚本职责：quality_audit首次保留原始对照/156条件与试听材料；boundary_audit显式控制尾部；java_parity_audit检查Java真实数值链；context_audit固定事件窗口检查前缀和电平；pipeline_suite冻结JAR比较12个提取配置。不同实验来源/版本/时间口径不混为一个准确率。
