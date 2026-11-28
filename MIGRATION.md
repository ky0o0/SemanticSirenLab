> v0.4 当前范围：仅Siren/Car Horn，铃/YAMNet正常流程已退役。 四天任务进行中，最新范围/状态见[README.md](README.md)。下方旧v0.3成绩/说明保留为历史，不代表本轮已重测。

# ThinkPad X14迁移与部署

> v0.3安装路径：本机原生Java启动器在中文目录会报java.dll缺失（17/25均复现）。请使用可写ASCII目录；空格路径及中文音频的GUI导入/真实AI已通过。未修改系统区域设置。

目标为Windows11 x64、32GB、内置麦克风、3.5mm连接XM6；这套硬件尚未到货。本机是Ryzen5 5600X台式机，不能把其性能作为ThinkPad成绩。全部无人值守迁移检查使用文件和静音输出。

## 源码方式

1. 解压最新迁移源码ZIP到本人可写的普通目录，避免Program Files等需要权限的位置。不复制`.venv`、`.venv-yamnet`或旧凭据。
2. 双击`Setup.cmd`。首次联网取得固定Python3.10.11、PyTorch1.13.1+cpu和兼容依赖、固定官方源码及39.pt并核验；项目内Temurin25用于`--release 17`编译。不会设置全局PATH/JAVA_HOME，也不需要GPU、Git或管理员安装器。
3. 需要铃声识别再运行`AuxSetup.cmd`，创建独立TensorFlow2.15.1 CPU环境。依赖完整锁定，Windows长路径用原生扩展路径处理，不修改注册表。该模块只分类，不分离铃声。
4. 运行`Check.cmd`、`ModelTest.cmd`、`Test.cmd`。设备检查只枚举，未得到麦克风不等于模型错误。没有本地许可音频时，相关媒体测试明确跳过；可先运行`scripts/dataset.ps1`恢复固定49条清单，下载均验SHA。
5. 运行`Start.cmd`。默认声音输出关闭，首次教程解释模式和边界。

Java源码/标准API兼容17，JDK25只是本项目构建工具。显式`LAB_JAVA_HOME`优先于项目JDK，随后才查系统候选；无需更改FRC。标准Setup下载专用JDK到项目.runtime；许可与固定摘要在vendor/jdk25-manifest.json，原发行版legal文件保留。仅在当前PowerShell设置该变量也不会修改全局环境。

Windows原生TensorFlow还需要微软Visual C++运行库，见[官方安装要求](https://www.tensorflow.org/install/pip#windows-native)。当前主机已存在msvcp140/vcruntime140_1（14.51.36247），因此新目录验证没有证明“缺少运行库的全新系统”也能直接运行。若新机报告DLL缺失，应由本人通过[微软官方入口](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist)安装；本项目不自动提升权限或代操作系统级安装器。

## 原生便携版

交付的SemanticSirenLab便携目录中有`SemanticSirenLab.exe`、`runtime`、`app`和`FirstSetup.cmd`。它由官方JDK25 jpackage app-image生成，包含独立Java运行时和FlatLaf，不注册系统服务、不修改文件关联。官方打包原理见[Oracle JDK25打包说明](https://docs.oracle.com/en/java/javase/25/jpackage/packaging-overview.html)。

首次运行`FirstSetup.cmd`，在app目录重建Python环境、下载固定官方模型；再双击exe。**这是含Java的便携启动器，首次仍需联网安装AI依赖，不是离线自包含AI包。** 为免跨设备路径错误和模型再分发不明确，包中不含Python虚拟环境、模型、录音或账号凭据。便携目录应整体复制，不能只拿exe；源码方式与便携方式任选一个主工作目录，避免分散结果。

便携目录顶层`Check.cmd`与`ModelTest.cmd`使用内置Java命令，不依赖系统JDK；Test页的静音性能子进程也使用它。打包已保留java.exe并用真实模型和子进程测速验证，避免默认精简运行时删除命令造成无效按钮。`app`内的源码构建/完整Test.cmd属于开发流程，需要通过普通Setup安装构建JDK；基础使用不需要该步骤。

源码构建便携版可运行`BuildPortable.cmd`；已有目标会拒绝覆盖，选择新输出目录。jpackage使用APPDIR计算根目录，JAR保留Java17 class61。源码包不包含JDK/Python二进制，模型来源/校验/许可边界见vendor清单。分发Java运行时需保留其legal文件及Temurin/OpenJDK来源说明，研究音频不随包分发。

## 更新与恢复

从本人已登录的GitHub克隆私有仓库后，可用`Update.cmd`。更新前关闭App及实验、保存源码修改。脚本核对准确仓库、main分支、干净工作区与开发租约，只执行fetch及fast-forward，之后核验依赖；不会自动stash、reset、强推或合并分叉。普通源码ZIP没有Git元数据，应解压新版到旁边目录，再重建环境并迁移本人需要的本地结果；不直接覆盖正在使用的目录。

开发电脑保留的本地main与脱敏备份快照历史不同，不能直接把它当普通克隆执行pull。Update会拒绝分叉；原有backup.ps1机制继续负责开发机私有推送。凭据不迁移，需要新机上传时由本人重新授权。运行与查看已有研究结果不需要账号。

中断矩阵可运行`ResumeMatrix.cmd experiments/原目录`。它核对逐例配置与完成字段，只把剩余case送到新的resume目录，原数据保留。代码版本变化必须按各例源码SHA分组，不能将多版本结果称为同一次冻结实验。全726条件已完成时，恢复工具会直接退出，不重启模型。非空输出目录默认拒绝覆盖。

## 本机迁移证据

本轮在work/migration-v3的不同绝对目录新建了核心与辅助环境，复用已核验官方下载资产及pip缓存，**没有复制任一venv**。由于首次锁清单漏了打包工具，发现并固定pip24.3.1/setuptools65.5.0/wheel0.48.0；新环境只校正这几个工具，未重复安装已正确的AI依赖。两个环境pip check通过。

另修复pip --target留下重复旧dist-info导致版本误报：仅在正确固定版本元数据同时存在时，把旧元数据移到项目.runtime隔离，不删除包代码；安装器以后仅安装缺失/不符的锁定项。已验证幂等重跑不会重装现有正确依赖。精确新目录证据在research/migration-final.json；它不包含用户绝对路径。

使用现有JDK17.0.16只读执行新目录的真实模型/PCM/重置、辅助YAMNet、故障/重启/上下文/多目标热切换和四页×三语言×双主题×三尺寸测试通过。另验证了原生便携exe的启动与正常关闭。它们仍是同一Windows主机；不能称为全新系统、目标ThinkPad或实体音频验收。精确最终版本、日志摘要及校验见当前研究证据和FINAL_REPORT。

## 到货后的本人室内验证

- 保持输出OFF，选择内置麦克风，确认真实采样率、声道、电平、波形和错误状态。不要自动保存环境录音。
- 3.5mm连接XM6，ANC由耳机操作。Windows输出设备可能显示Realtek/系统扬声器，不一定叫Sony。
- 系统音量从最低开始，明确点击输出，检查立即静音、Stop、AI OFF、换目标、拔插和退出。数字限幅未等同声压测量，不在道路上试验。
- 验证与其他应用共享音乐。代码未使用独占模式，但驱动/系统行为需实测。
- 在该机重测三档及多模块，先从单目标静音开始；双目标独立建议先试1664帧/1线程。内存容量不同不保证CPU延迟更低。
- 有可靠同步声学参考时再测真实端到端。模型计算、IPC、块等待、分类窗与ADC/DAC/声学链路分别记；测不出就留空。
- 检查Windows实际DPI、多屏、睡眠恢复与权限。自动化不会为此改系统设置或自动重启电脑。
