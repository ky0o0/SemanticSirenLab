# ThinkPad迁移

## 一键入口

| 文件 | 行为 |
|---|---|
| Setup.cmd | 在项目内创建Python环境、安装固定CPU依赖与研究绘图库、取得并校验官方源码/39.pt、编译Java17目标 |
| Check.cmd | 检查JDK/Python/模型哈希，枚举输入输出设备；不打开麦克风或播放 |
| Start.cmd | 启动三页桌面App；输出默认关闭 |
| Test.cmd | 官方模型、流式/多块、采样率、协议、异常/资源关闭等自动测试；不播放 |
| Benchmark.cmd | 1分钟有状态Java/Python静音通信测试，结果保存到新目录 |
| Research.cmd | 全套混合/负样本/采样率实验，按需下载许可素材，每次新目录；-Tune追加CPU矩阵 |
| GitHubLogin.cmd | 可选：仅在需要备份的新电脑上本人授权；安装和启动不要求GitHub登录 |

长测试：`Benchmark.cmd -Long`运行1、5、15、30分钟；再加`-Include60`追加60分钟。每次测试使用冻结JAR副本和新目录，保留退出码/失败文件，不覆盖以前的测试。

## 迁移源码包

解压`SemanticSirenLab-migration.zip`，进入里面的SemanticSirenLab目录。**不复制桌面`.venv`或`.runtime`作为新机虚拟环境**；Setup会重新创建。包内包括源码、许可、样本来源与哈希、脱敏真实CSV/JSON和图表，**不含任何录音、模型或登录凭证**。Benchmark首次需要样本时通过固定公开地址下载并核验；完整数据集可运行`scripts/dataset.ps1`。本机完整原始实验与录音保留在experiments、samples。官方22MB checkpoint按固定URL下载并核验SHA256，不需要RTX或CUDA。

目标机需要Windows11和JDK17或更新JDK；编译始终--release17。优先复用已有JDK；标准目录查找失败时，仅在当前PowerShell设置`$env:LAB_JAVA_HOME='你的JDK路径'`。不改全局PATH/JAVA_HOME，不改FRC。若新机没有JDK，安装需要本人处理系统安装器/许可证，当前脚本不会代签许可或提升权限。官方源码可由固定哈希ZIP取得，不再强制要求新机安装Git。

先Setup，再Check、Test，最后Start。Test不要求下载录音：无本地数据集时明确跳过媒体哈希测试，其余模型/协议测试正常执行，不冒充数据集已校验。Results可以直接读取包内research/data的历史结果；本机有原始experiments时优先原始记录并去重。Setup失败会停止并给出命令/哈希错误，不替换其他AI模型。源码文本哈希在CRLF→LF后计算以兼容Git换行设置；权重、wheel和下载ZIP按原始字节校验。

运行时下载目前针对Windows x64；ARM设备及其仿真兼容性未验证。GitHub凭证使用Windows当前用户DPAPI，只留在原电脑；新机若需要push应重新本人授权，详见GITHUB_BACKUP.md。仅运行App不需要Git或GitHub。

## 本轮验证范围

当前桌面上已进行原环境Setup/Test；另用迁移包在**不同目录新建Python虚拟环境**进行安装复核，结果保存在experiments/migration-verification及开发记录。它仍是同一Windows电脑、复用同一JDK，不冒充ThinkPad或全新操作系统验收。最终安装状态以该目录实际日志和TODO为准。

## 到货后的硬件顺序

1. 关闭输出，选择ThinkPad内置麦克风，确认采样率、声道、波形、电平和错误提示。不自动录音或修改系统麦克风隐私权限。
2. 3.5mm连接XM6，耳机自己开启ANC。输出设备名称可能是系统扬声器/Realtek，而非Sony名称。
3. 室内用最低系统音量和低App增益，显式开启输出；检查立即静音、Stop、AI切换、程序退出和设备拔插。出现不适或反馈立即停止。
4. 验证与音乐程序共享播放；当前代码未调用独占音频API，但驱动行为尚需实测。
5. 测同样CPU配置矩阵，再比较416/832/1664帧延迟与资源；不直接套用台式机数据。
6. 只有具备可靠同步声学参考时才填写实际端到端延迟；当前现有设备不足时保持待验证，不要求购买硬件。

研究方法与录音分析边界见docs/EXPERIMENT_PROTOCOL.md。所有佩戴测试仅限室内受控研究，不在实际道路上验证安全性。
