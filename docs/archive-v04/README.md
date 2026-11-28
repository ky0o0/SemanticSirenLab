# SemanticSirenLab v0.4（四天研究开发中）

Windows / Java17兼容 / Python+PyTorch CPU / 官方Semantic Hearing 39.pt。仅提取 **Siren和Car Horn**，不训练、不改权重或网络。默认关闭声音输出，仅用于室内受控研究，不是道路安全保障。

v0.3有效代码、研究与旧包保留；正常界面/安装/文件/批量/测试入口已移除铃与YAMNet。旧环境未删除，历史见docs/archive-v03与research/data；不再自动启动、下载或检查TensorFlow辅助环境。AuxSetup/AuxTest已退役。

## 使用

1. 本机已有环境可直接Start.cmd。新机把源码解压到可写ASCII路径，运行Setup.cmd、Check.cmd、ModelTest.cmd，再Start.cmd；不需要RTX/CUDA。
2. Test导入许可音频，选警笛/喇叭。联合是一个输出，独立策略有各目标真实分量。先文件静音验证，再由本人决定室内低音量设备测试。
3. Experiment可保存/读取JSON、SNR/区间/声道/采样率等参数；当前矩阵按钮是482个仅警笛/喇叭的历史条件子集，不必重复已有效完成的旧条件。含退休目标的配置明确拒绝。
4. Results显示真实运行与历史记录，空白表示未测。历史铃记录不代表v0.4能力。三语/深浅主题和缩放支持；物理DPI/多屏仍待实测。
5. Stop/立即静音保留，输出默认OFF，不恢复先前打开状态。AI OFF只暂停软件处理并静音，不控制XM6 ANC。

Test.cmd执行无声自动回归；Benchmark.cmd执行基本文件性能测试；Research.cmd用于独立新目录的离线研究。ResumeMatrix.cmd只补已请求范围内未完成条件，不覆盖旧数据。Update.cmd仅允许干净分支快进，实际新机GitHub登录由本人完成。

本机中文原生安装路径存在java.dll启动限制，ASCII含空格路径已验证；中文音频文件可用。首次安装仍需联网获取固定Python/依赖/模型；不会复制venv。旧v0.3便携包含旧范围，不要把它当本轮最新版；新包状态以FINAL_REPORT与交付清单为准。

## 当前研究证据

- 156个针对性SNR/声道条件，11个非程序化参考（11来源组）+2合成数学控制；不是156段独立真实录音。
- 原始官方forward/流式39组对照中18组超预设1e-4容差，原失败保留。给两条路径显式相同补尾后39组通过，最大误差2.369e-6。
- 实际Java PCM/IPC 9组全部通过：Java和Python适配器逐样本相同，与相同边界官方输出最大差3.600e-7。声卡/耳机不在该测试范围。
- 官方原始forward也会严重削弱部分喇叭；高SNR负改善在精确合成控制中也存在。不能只归因参考污染，也不能从这些例子推断所有现场效果。
- 原始参考/混合/背景/官方及App输出保存在experiments/quality-audit-v04。仅本机试听包在同级SemanticSirenLab-listening-v04-local.zip：10对、8来源、标签全空、未播放。未来人工笔记默认禁止自动导出。
- 旧49录音/48来源组、726矩阵、21配置与有效长测保留，不能改称本轮新成绩。新12配置和上下文研究状态见DEVELOPMENT_STATUS与真实suite-status。

## 阅读与学习

- [质量方法](docs/QUALITY_METHOD_V04.md) / [实际结果](docs/QUALITY_RESULTS_V04.md)
- [四页真实窗口截图](research/screenshots-v04/README.md)
- [Java与Python初学代码讲解](docs/PYTHON_JAVA_GUIDE_V04_ZH.md)
- [v0.4架构图](docs/ARCHITECTURE_V04.md) / [Windows有线、蓝牙及音乐共存](docs/WINDOWS_AUDIO_V04.md)
- [日文发表参考](docs/PRESENTATION_V04_JA.md)
- 完整资料见RESULTS、BENCHMARK、DATASET、RESEARCH、MIGRATION、CHANGELOG、TODO、AUDIT、FINAL_REPORT。

## 持续开发

每小时本会话自动任务semanticsirenlab已重新创建并核验ACTIVE，按AGENTS租约/互斥恢复最新TASK_SPEC和队列，截止2026-12-02 13:11 JST。休眠、离线、应用关闭或额度不足会中断，不承诺无条件执行。无人值守只用许可文件/静音，不打开mic或播放，不上传私录/模型/凭据，不改FRC或系统安全，不付费/重启/绕过额度。普通commit后通过既有backup.ps1向现有私有仓库普通推送。

ThinkPad/XM6/真实双耳/声压/听觉质量/声学端到端延迟/设备拔插与睡眠/实际蓝牙及音乐共存仍待本人验证。

## 本轮后续验证已完成

最新冻结回归research/verification/20261128-135728：52项Python、Java17/class61、真实UI文件流程通过，源码稳定。另完成72上下文、36状态控制、9前看补齐控制、18性能配置、21线程一致性；详见[起始状态与性能报告](docs/STATE_PERFORMANCE_V04.md)。

Test/Experiment新增默认关闭的“人工静音历史”文件实验选项，可验证部分短喇叭的冷启动影响，但背景漏出可能增加，实际计算成本与帧数另报并计入文件RTF。它不是录到的前史，不应用到Live，也没有改模型。CPU档位未因微小差异盲改。

本轮阶段包使用v0.4-stage1文件名，尚不是四天任务最终完成声明。新的1/5/15/30分钟及2分钟受控CPU负载测试单独保存于experiments/extraction-long-v04；只有status明确完成后才能报告为新成绩。后续小时任务根据租约和该项目进程跳过/恢复。
