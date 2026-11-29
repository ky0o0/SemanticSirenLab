# v0.6.2 交付与继续开发记录（P72 / S73 / D74 / D75）

本机Windows桌面已经创建SemanticSirenLab快捷方式，固定指向现有项目StartDetection.cmd，未指向固定便携版。默认日本救护车和原有alexgrohl音乐自动加载，不必导入；13个场景均有名称、实际时长、类别及目的，自定义导入保留。当前可运行App JAR为b274a559、111个Java17 class。

## 本轮实际完成

- P72：13个已有研究音源，11真实录音/2明确人工混合，三语元数据和安全后台校验/准备；全13源实际准备与默认自动加载通过。真实GUI完整模拟及32窗0跳过1提示、148.845714s WAV、静音试听定位/关闭通过。固定四PCM区间误差0 LSB。完整方法/来源限制见PRESETS_V062.md。
- S73：Desktop实际快捷方式创建/属性读回；中文重定向目录的COM保存问题已解决，不改系统设置。CreateDesktopShortcut.cmd可重建。快捷方式不自动播放/录音，正常手动启动默认静音。
- D74：导出采用完整临时文件后发布，取消/IO错误保护已存在目标，防止覆盖复制期间新出现的文件。10项实际Java17文件检查、真实GUI覆盖确认/字节相同通过；未模拟断电/磁盘满。见EXPORT_D74.md。
- D75：三正常交付包及单独本地研究音源包完成；CRC/隐私/源码对应/构件SHA全部通过，4733个归档源码与冻结工作区及原生app内源码完全相同。冻结源2b167c8646b83d8dbd0b9f922baf54e3a9859321，私有快照806ba893265677f2ca6c76463d8f66b8db2b1d4f；之后的交付证据/进度文档提交另行同步，不回写冻结包。
- D76a：本机单独原生EXE的设备枚举exit0；未安装Python/音源的原生目录实际GUI显示FirstSetup/DetectionSetup和音源恢复提示，不启用未加载的完整模拟/生成按钮。仅本机首启，不是ThinkPad或干净Windows安装完成。截图只保存本App，未保存文件选择器或其他文件窗口。

## 文件位置与迁移

以下文件在项目同级outputs：

|文件|字节|用途|
|---|---:|---|
|SemanticSirenLab-migration-v0.6.2-presets.zip|57904986|完整迁移源码/说明/研究，不含环境与模型|
|SemanticSirenLab-data-v0.6.2-presets.zip|50779943|真实CSV/图表/方法及旧有效研究|
|SemanticSirenLab-native-v0.6.2-presets.zip|88566287|原生App及公开Java运行时；首次安装Python与模型|
|SemanticSirenLab-presets-v0.6.2.zip|5118242|13条登记的许可研究音源及归属；只在本地，非商业研究|

全部SHA见同级DELIVERY_CHECK-v0.6.2-presets.json及research/verification/delivery-v062/delivery-check.json。原生可运行目录：SemanticSirenLab-portable-v0.6.2-presets/SemanticSirenLab/SemanticSirenLab.exe。本机日常使用桌面快捷方式即可，使用现有项目依赖。

ThinkPad迁移：解压源码或原生包→执行相应DetectionSetup/FirstSetup→关闭App，把单独音源ZIP拖入项目（原生包是app目录）的RestorePresetAudio.cmd→由本人另行复制已下载音乐到Downloads/Music，或保留自定义导入。没有复制venv、模型或未确认分发音乐。源码项目可运行CreateDesktopShortcut.cmd建立指向其StartDetection.cmd的最新项目快捷方式。音源恢复4项校验及13条已有文件跳过通过，源信息许可限制不因迁移而消失。

## 未验证与下一步

所有本轮实验和GUI均静音，没有开启实体麦克风/播放设备，没有人工试听或编造检测准确率。ThinkPad新机安装/CPU、实体耳机与麦克风/回声、外部音乐真实播放、声学延迟、可靠事件和负样本标签仍待本人。39.pt历史代码/模型和所有研究保留暂停，YAMNet默认目标/阈值未更改。

每小时同一自动化保持ACTIVE至2026-12-02 13:11 JST，需开发租约且不绕限制，不保证休眠/离线/额度不足期间执行。接下来D77优先核查开发保护脚本当前只识别python/java进程、未识别原生SemanticSirenLab.exe的代码缺口，先实际受控静音复现再修复；并检查打包命令的旧包保留及可选FloatLite安装包装兼容。D76b再按实际必要性检查源码迁移路径，避免重复安装。该交接不是宣称全部四天工作完成，不需要本人回复。
