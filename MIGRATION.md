> 2026-12-01 E133：研究固定源码的普通Git导出原字节不一致已复现并以文件级属性修正；未改代码内容/旧哈希/参数，仅13输入的指纹守卫检查，非完整迁移或硬件验收。详[字节说明](docs/GIT_BYTE_PINS_E133_ZH.md)。E13066训练源、E131仍未训练，当前App e96d7681。

> 2026-12-01 D132／E130：当前源码/本机开发JAR含D132恢复修复，Java17/25组件检查通过；原已验收SemanticSirenLab-source-v0.9.1-D111-20261201.zip仍是旧稳定迁移包，未包含D132及E121以后研究。新版迁移包等合并GUI验收再生成，不能把旧包当成含D132版本；原包不覆盖，最新源码通过Git备份取得。

> Windows解压建议选择较短的可写ASCII路径，例如C:/SirenLab。当前深工作目录下普通解压遇到历史研究快照路径长度限制；本轮通过单次扩展路径完整解压并离线复核成功，没有修改系统长路径设置。最新0.9.1源码包位置及SHA见research/verification/capture-d111b/delivery-source.json；原E118-r2／0.7.3保留。

## 0.9.1的附加检查

新源码包含门控恢复修复。环境准备后可运行TestVirtualCapture.cmd，用生成PCM检查10组与跨提示恢复；无需模型或实体麦克风，输出独立时间戳.runtime目录。原预注册D111研究入口故意固定旧源码哈希，请用新测试入口检查当前版本；已保存数据可用python scripts/verify_capture_d111.py离线复核。ThinkPad实体性能与耳机验收仍待。

> 0.7.3三包已通过CRC／隐私／5272源码对应及实际原生首启，完整SHA在父目录DELIVERY_CHECK-v0.7.3.json；本机缺依赖状态检查不等于干净ThinkPad验收。14音源包复用v070，音乐／模型／venv／私人试听材料不分发。

> 0.7.3新包准备中，见docs/DELIVERY_V073_ZH.md及最终外部DELIVERY_CHECK-v0.7.3.json。新data包补齐当前方法／协议／只读数值复现器；匿名试听音频与映射仅本地，不迁入公共包，旧v072r1不变。

> R98数值复现可直接用`ReproduceJapaneseControls.cmd`，只需既有检测Python／NumPy和Git中的数值资料，不必安装旧提取PyTorch环境或绘图库，也不需要Java开发工具；开发Java测试仍用PrepareDeveloperTests／DeveloperChecks。

> D99现在提供`PrepareDeveloperTests.cmd -CheckOnly`、`PrepareDeveloperTests.cmd`及`DeveloperChecks.cmd`。先完成DetectionSetup／FirstSetup以便用项目Python取得租约；已有JDK17+与实际Java17复用，只缺失部分在项目内安装。38完整性／108虚拟桥等检查默认无AI／无声音；不把便携JRE25当成javac或Java17实测。方法与未验证安装路径见docs/DEVELOPER_TESTS_D99_ZH.md。

> 开发测试补充：TestSavedResults／TestSessionBridge需要含javac的JDK17+以及项目Java17测试运行时；原生包附的JRE25可运行App，但不含编译器。需要开发测试时，先按既有scripts/setup_jdk.ps1和scripts/setup_jre17.ps1准备项目内工具，不修改全局JAVA_HOME；原生DetectionTest.cmd基本模型验证与开发测试编译器不是一回事。v072r1包不改，新R98数值可在Git版本通过report_japan_control_r98.py缓存复现，不需模型或音频。

> v0.7.2迁移源码冻结及包目录见docs/DELIVERY_V072_ZH.md，最终SHA／CRC及启动证据以父目录DELIVERY_CHECK-v0.7.2.json为准。新增TestSavedResults.cmd与TestSessionBridge.cmd；旧14音源包复用v070，不复制私有缓存／音乐／venv／模型。

# v0.7 当前迁移入口

桌面快捷方式固定指向现有项目StartDetection.cmd。新机仍DetectionSetup→CheckDetection→TestDetection→StartDetection，重建Python环境，不复制venv或模型。新14许可预设包另行恢复，不分发alexgrohl原曲；本地自行放入Downloads或导入。新默认0.20／1，可选Mute，启动不自动播放。TestOutputModes/TestDetectionDefaults/TestSynchronizedCharts提供针对性检查；后两者需已有真实五模式结果。合并阶段新包将单独命名，不覆盖v062历史包。

> v0.6.2预设迁移：源码/原生包仍不含音频、音乐、模型或venv；另复制本地SemanticSirenLab-presets-v0.6.2.zip，安装依赖后关闭App并拖入项目的RestorePresetAudio.cmd。原生包时使用app目录的该命令。默认alexgrohl音乐需本人复制到Downloads/Music；来源/许可详docs/PRESETS_V062.md。持续开发用源码项目，运行CreateDesktopShortcut.cmd创建指向该项目StartDetection.cmd的固定桌面快捷方式；移动项目后重建。该快捷方式没有指向固定版本便携包。

> v0.6 操作体验更新：默认本地 alexgrohl 音乐、一键完整模拟、真实 AI 驱动 WAV 与三轨独立进度/导出；完整说明及验证范围见 [SIMULATION_V060](docs/SIMULATION_V060.md)。旧实验结论不变。

# v0.5.2 迁移补充

检测仍使用默认YAMNet Keras；新移动候选仅研究、差异大，不能自动替换。偏好重启只恢复数值，始终不恢复实体输出/麦克风/会话/私人路径。`TestJava17.cmd`可下载并校验项目内Temurin17 JRE，实际运行检测/控件/通信；不会复制虚拟环境、修改PATH/JAVA_HOME或探测FRC。原生包仍由既有JDK25的jpackage生成并自带JRE，Java17独立验证是额外兼容证据，不代表ThinkPad已经实测。SDK许可和实际硬件待本人。

## 先前迁移说明保留

> v0.5.1更新：精确分窗、显式文件尾上下文、EOF恢复和异步系统遥测已完成。15min 1873/1873为处理完整性；同步遥测造成时钟迟到，修复后仅完成30s验证，30min仍待执行。详见docs/DETECTION_EOF_TELEMETRY_V051.md及docs/DETECTION_PIPELINE_V051.md。新阶段包v0.5.1-window保留旧版；最新交付源/备份提交与SHA见同级DELIVERY_CHECK-v0.5.1-window.json。当前静音验证窗口供本人查看，正常使用请关闭它再StartDetection.cmd。

# v0.5检测模式迁移

新机解压最新源码ZIP至可写ASCII路径，运行DetectionSetup.cmd、CheckDetection.cmd、TestDetection.cmd、StartDetection.cmd。仅获取项目内固定Python3.10、49项锁定YAMNet依赖、官方资产和需要的JDK；编译--release17。不需要PyTorch/39.pt即可使用新检测，旧功能另运行Setup.cmd。不要复制任何.venv/.venv-yamnet/.runtime，也不要上传私人导入缓存。

原生App阶段包内FirstSetup.cmd改为检测环境准备，FirstExtractionSetup.cmd保留旧功能准备；旧ModelTest/Check仍针对提取，检测用DetectionTest。ThinkPad与新机从零下载尚未实机验证。更新优先解压新版本到新目录，不覆盖旧环境和研究数据；原生EXE不承诺热更新，源代码Update.cmd仅安全快进。以下旧提取迁移细节仍保留。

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
# v0.5.3 可选 CPU 研究入口

默认检测仍按DetectionSetup.cmd/StartDetection.cmd安装运行。需要原图全浮点研究时，再运行SetupFloatLite.cmd/StartFloatLite.cmd：创建独立.venv-litert，14项精确wheel哈希锁；从原官方HDF5转换，先做固定数值检查和独立运行时控制，再启用本地编译文件。不会复制当前虚拟环境，不要求RTX/CUDA，不上传模型。兼容前端的旧本地产物和失败数据保留但新入口不接受它。

Java17实际运行和当前Windows的文件流程已经验证，ThinkPad从零安装、硬件/耳机/声学表现仍待测。可选项目JRE17由scripts/setup_jre17.ps1下载校验；性能脚本支持-Java17、-Backend litert-float及-UseBuiltJar -ExpectedJarSha256，避免测量时重建覆盖构件。

研究音频可在检测环境安装后运行FetchResearchAudio.cmd，下载固定版本已筛选语料；活动开发或实验会阻止其独立租约，不强制停进程。原录音不在源码包内。新来源对照用scripts/new_source_float_study_v053.py先准备独立输出目录，再--run；原始源码/模型/清单SHA若改变则拒绝旧协议，需要新建研究输出，不能覆盖旧成绩。


> 2026-11-29 v0.5.3更新：60min及750窗对照已完成；实际四页静音GUI与导出已验证。源码/CSV/截图见docs/DETECTION_RESULTS_V053.md、docs/WORKSPACE_V053.md。最终显示后继JAR9bf2180不冒充冻结1306dcb的60min构件；新迁移包使用v0.5.3-workspace独立命名，旧包不覆盖。


## 新机先复核缓存研究

完成项目Java/Python环境后运行ReproduceCachedResearch.cmd，可从源码附带公开CSV逐行复现4575行状态计算，不下载AI模型或原音频、不需要旧机私有521矩阵。它不替代新机器的真实推理和声学测试。TestAudioFaults.cmd仅内存代理/关闭设备的GUI回调；TestBackendFailure.cmd需默认YAMNet环境及已许可fixture，只终止经核实属于本测试的分类器，支持-Backend litert-float。三者共享开发租约，不抢其他作业。当前旧固定v054-safety包不包含之后新增研究命令，使用最新研究源码补充包获取，旧包不覆盖。


## 当前0.9.0研究环境

正常入口仍StartDetection.cmd／同一桌面快捷方式，原YAMNet默认。新增EfficientAT是独立本地研究，SetupEfficientATStudy.cmd只在项目目录准备已固定CPU依赖和官方源码／权重，不需要RTX，不复制venv。迁移源码包不含这些下载资产、新24原音频或训练检查点。E115检查点保存在原电脑.runtime，仅供继续本地研究；公开包不能假装携带可恢复训练状态。模型新准备仍不自动启mic或播放，硬件需本人验证。


E118源码r1包使用scripts/package_research_source.py保护12个冻结研究文本的原始字节SHA；Git导出换行差异只按已保存哈希恢复LF/CRLF，不修改实验数值或标准。首次候选包已保留但不是最新验收包。新源码包不包含本机完整后验／训练检查点、音频和运行时，不能声称在干净电脑无需恢复材料即可复现所有研究；已有完整summary是历史结果，不表示新电脑已拥有原音源。

源码包最新验收以E118-r2为准：r1还发现早期split.csv的CRCRLF双重换行保存格式，已按原SHA精确恢复，没有清洗历史数值或重新训练。原/r1失败包保留，不能作为最新交付。未来新CSV写入应显式控制newline，不能悄悄改历史协议哈希。
