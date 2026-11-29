# v0.7.1-adaptive 合并交付

当前源码启动入口仍是项目 `StartDetection.cmd`，桌面同一快捷方式无需替换。新版本加入自适应／固定模拟降音、双图独立警告图层、真实状态恢复修正、研究CSV保护发布，以及原生程序开发互斥识别。方法与数据见 `ADAPTIVE_D92_ZH.md` 和 `RECOVERY_D91_D77_ZH.md`。

本批迁移文件位于项目父目录：`SemanticSirenLab-source-v0.7.1-adaptive-r2.zip`、`SemanticSirenLab-data-v0.7.1-adaptive.zip`、`SemanticSirenLab-native-v0.7.1-adaptive-r2.zip`，SHA与源提交／私有快照以同目录 `DELIVERY_CHECK-v0.7.1-adaptive-r2.json` 为准。旧v070、v062固定包不覆盖。

首个v071源码／数据ZIP通过CRC与隐私检查，但原生打包在Windows PowerShell Expand-Archive清理.gitattributes时报错，未产生成功原生镜像。r1改用已有Python解压后暴露真正原因：深层历史快照解压路径最长269字符，超过旧Windows路径限制。r2使用项目专用唯一短临时目录（最长192字符），不修改系统长路径设置，也不删除历史。失败暂存及早期源码包全部保留。数据包没有变化，继续使用已验证文件，不重复生成。

14条预设目录与SHA未变，可复用已核验 `SemanticSirenLab-preset-audio-v0.7.0-14-scenes.zip`，无需再下载或复制生成相同音源包。迁移后运行 `RestorePresetAudio.cmd` 或对应恢复脚本选择该本地包；不把14种混合条件当成14条独立录音。默认alexgrohl音乐为用户本地文件，不在任何迁移包中，迁移时由本人自行复制到新电脑Music／Downloads，仍支持自定义导入。

源码／原生包不带Python虚拟环境、AI权重、凭证或私人录音。原生附公开JRE25，而所有App类编译为Java17。`FirstSetup.cmd`重新建立CPU检测环境；官方39.pt旧提取路线保留独立入口，默认运行YAMNet。可选Float入口不替代默认Keras模型。安装、下载校验和设备检查见根目录MIGRATION.md，未在干净ThinkPad验证。

验证采用修改相关范围，未重跑有效长期研究。D92数学10组、Swing／恢复6组、源身份3组、配对五WAV／每个最终dBFS图点校验；真实GUI四种图层、同步定位／静音播放／恢复状态。D91a新增9组CSV、10组共享复制回归、12组资料路径检查及真实GUI导出；D77原生漏识别真实前后复现、5组guard测试。研究数据不是分类准确率或实际耳内声压，所有超目标区间均保留。

尚未验证：本人听觉／真实麦克风／XM6与3.5mm蓝牙／外部Spotify浏览器实播／ThinkPad性能／真实声学端到端。D91b检测历史CSV＋JSON双文件事务尚待独立完善；不能把研究浏览器单文件保护当作所有导出原子性。小时恢复任务与2026-12-02 13:11 JST截止保持。
