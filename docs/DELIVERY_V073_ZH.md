# v0.7.3 合并交付候选与核验方法

本次冻结包含D99项目内开发测试工具、R98三日本源控制研究、R100窗口／斜坡消融、R101边界假设对照、D102安全本地报告排版与第12研究条目、D103后续试听准备脚本和非敏感汇总。模型、生产DSP、默认阈值.20／.20、确认1和250/150 ms自适应控制保持。D103音频／匿名映射仅本地，不在交付中，没有人耳评分。

日常桌面快捷方式仍指向当前项目StartDetection.cmd；正常允许低音量但不自动播放，Mute可选，实体麦克风手动。源码Java17兼容，133类major61及实际Java17针对性测试通过。测试JAR固定为c6712c0690da6d57b96ab9af17099f48a6c12306727429fc509703758baf23e2，原生包附Java25运行时，不代表提供Java编译器。

新包计划位于项目父目录，不覆盖旧v072r1：

- SemanticSirenLab-source-v0.7.3.zip：源码、脚本、文档、公开数值／图和来源清单。
- SemanticSirenLab-data-v0.7.3.zip：公开数据和图，补齐当前方法、预提交协议及只读数值复现脚本。
- SemanticSirenLab-native-v0.7.3.zip：同一已验证JAR的原生启动器和公开Java运行时。
- 14预设音源包复用SemanticSirenLab-preset-audio-v0.7.0-14-scenes.zip，不重新下载。alexgrohl音乐须本人已有文件或自定义导入，不再分发。

发现并修复data选择器只硬编码旧方法的问题：新包纳入docs根目录的公开Markdown、research/protocols公开JSON及R98/R100/R101的必要数值整理脚本。既有v072r1数据包不回写；新包实际内容、SHA和复现检查完成前不能称新交付通过。

FirstSetup.cmd准备检测Python／官方下载校验模型；不复制venv、.runtime、账号凭证或音频。开发测试另用PrepareDeveloperTests／DeveloperChecks，已有工具复用。源码或原生目录请选择可写ASCII路径，不修改全局环境或安全设置。

最终以父目录DELIVERY_CHECK-v0.7.3.json为准：必须包括三ZIP CRC与隐私检查、源码和原生逐文件相同、JAR SHA、133个Java17类、当前方法／协议覆盖和实际原生首启正常关闭。当前文档写于冻结／打包前，不冒充这些检查已经通过；核验报告在Git后续追加，旧包字节不改。

原生无Python、模型、音乐或预设音频时，首次窗口应清楚提示缺资产；这项检查不等于新机依赖下载／ThinkPad／声卡已验证。既有模型／长稳结果继续引用冻结版本，不为打包重跑。真实耳机、麦克风、蓝牙、Spotify／浏览器实播、声学校准和人工试听均仍待本人。
