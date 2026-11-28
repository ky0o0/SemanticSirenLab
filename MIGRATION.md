# v0.4 ThinkPad X14迁移说明

优先有线3.5mm耳机和电脑麦克风；无人值守迁移验证使用许可文件、静音，不打开设备。

## 选择交付

- 源码：同级SemanticSirenLab-migration-v0.4-stage1.zip。解压到可写ASCII目录（可以含空格）。运行Setup.cmd → Check.cmd → ModelTest.cmd → Start.cmd。Java17兼容；可用私有JDK25以--release17编译，不依赖RTX/CUDA。
- 原生App：SemanticSirenLab-portable-v0.4-stage1.zip，整个目录一起解压，先FirstSetup.cmd再启动SemanticSirenLab.exe。含Java运行时与顶层Check/ModelTest，不含Python环境或模型；第一次需要联网下载固定资产。不需要复制venv。
- 数据：SemanticSirenLab-data-v0.4-stage1.zip含脱敏CSV/JSON/图表；完整源码包也含文档/截图。试听音频单独留本机SemanticSirenLab-listening-v04-local.zip，不上传私有Git或混入源码包。

是否已正式生成并核验，以同级DELIVERY_CHECK-v0.4-stage1.json、DELIVERY_SHA256-v0.4-stage1.json为准；目录名不是通过证明。

## 依赖与模型

仅官方39.pt、CPU PyTorch和核心研究依赖。正常流程不安装YAMNet/TensorFlow，不运行退休的AuxSetup/AuxTest。旧环境与源仅历史保留。模型URL/版本/SHA在vendor/manifest.json，下载后校验再反序列化，不接收任意用户pt文件。Python3.10、pip和核心依赖锁可重建。音源下载许可/格式/hash见DATASET及samples的两个manifest，不上传私人文件。

## 已验证与未验证

本机已验证Java17、重建环境/原生运行、ASCII含空格安装路径、中文音频路径；新v0.4构件另做真实模型和正常关闭核验。中文原生安装目录在本机存在java.dll启动限制（17/25均复现），请使用ASCII目录，不修改系统区域或安全设置绕过。

Windows VC++运行库本机存在；若新机缺失，需本人按官方系统安装程序处理，脚本不静默更改系统。ThinkPad/XM6、蓝牙、真实声卡格式/延迟/热插拔/睡眠/音乐共存未实测，先文件静音测CPU/RSS和队列，再本人室内低音量验证。三语/主题和模拟缩放不是实际多屏DPI验证。

## 更新与复现

现有私有仓库ky0o0/SemanticSirenLab保持私有。Update.cmd只接受正确Git根目录、干净main、租约无冲突，fetch后仅快进；不stash/reset/强推。新机本人GitHub登录仍需要本人操作。源码ZIP不是Git克隆，不能假装已测远端更新。

先运行Test.cmd基本回归；Benchmark.cmd及新的profile/long脚本各用新输出目录。不要重跑旧有效726矩阵或长测来凑成绩。ResumeMatrix按executed_case_ids只补原请求未完成项。模型、权重、网络不变；文件人工历史默认OFF，其额外计算和背景漏出风险单列，不用于Live。

四天恢复任务绑定当前电脑与会话，不是随ZIP迁移的系统后台服务；目标机若需继续调度应由本人在对应会话重新配置。任何未实测设备功能仍标待验证。
