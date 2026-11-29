# v0.7.0-hearing 固定交付

本批源码冻结于2d1129d9eb3303d5a45c7ac7236e8c59942d71e9，私有快照fc7552fa22c0257f752348f5a3251caafffd48bd；代码JAR edc68ed06ae13cd5a38791fbda5bad501d515eedaa7bb0db973f792aaf0ad081，124个Java17 class。随后追加功能不覆盖这些固定包，日常仍从原桌面快捷方式StartDetection.cmd使用现有源码的最新构件。

父目录有四个包：SemanticSirenLab-source-v0.7.0-hearing.zip（62956403B）、data（51695107B）、native（93649819B）、preset-audio-v0.7.0-14-scenes（9188713B）。完整文件名／SHA／校验见父目录DELIVERY_CHECK-v0.7.0-hearing.json及research/verification/delivery-v070/delivery.json。原生展开目录为父目录SemanticSirenLab-portable-v0.7.0-hearing/SemanticSirenLab，FirstSetup重建检测Python环境，原生附公开JRE25但程序代码兼容Java17。

四包CRC通过；源码／数据的隐私检查与原生打包隐私检查通过。4846个源码文件与原生app目录逐字节相同；对冻结Git797文件原字节相同、4049只有换行差异（其中一个旧157B脱敏日志有CRCRLF，明确保留未改），无语义差异或额外未跟踪文件。程序JAR与本机相同。14个许可预设在新独立本地目录恢复及再次跳过相同文件均通过，未覆盖已有修改文件。

不打包venv、AI权重、alexgrohl原曲、账号凭证或私人录音。14源包单独本地分发并遵守非商业／各来源许可，不推送音频到Git。新机执行DetectionSetup→恢复音源包→CheckDetection/TestDetection→StartDetection；默认音乐需本人已有文件或自行导入，模型依官方下载脚本重建。

本版本有环境等长45秒、五模式、同步双图、可选Mute／启动不自动播放、新默认0.20／1与旧研究保留。两组实际数据及方法见DEFAULTS_D90.md和HEARING_SIMULATION_V070_ZH.md。原生JAR及源码一致性已经核验，没有把它冒称在全新ThinkPad完成安装或听觉/声压实测；最新Results新条目可见补查待本人不操作窗口时完成。

最新追加的自适应音乐降音／独立图层开关进入下一开发阶段，不改本次固定结果或旧包。
