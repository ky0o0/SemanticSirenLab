# v0.7.2 合并交付

本轮源码冻结包含D93试听／配对导出、R94/R95真实研究与失败、D96完整身份核对后跨启动复用，以及D97有界会话桥处理。当前测试JAR SHA及132个Java17类见`RELEASE_SOURCE.json`；模型／官方权重没有改变，原生包附公开Java25运行时，源码仍Java17兼容。

同一桌面快捷方式继续指向当前项目`StartDetection.cmd`，不会固定到便携版。默认允许低音量、启动不自动播放、Mute可选，麦克风手动。自动验证主动静音。四页真实截图和最终保存结果复用在`research/verification/delivery-v072`，未上传音乐或处理WAV。

新交付文件放项目父目录，旧v071r2等全部保留：

- `SemanticSirenLab-source-v0.7.2-r1.zip`：完整可迁移源码／脚本／文档，排除私有运行时、凭证、模型与音频。
- `SemanticSirenLab-data-v0.7.2.zip`：非敏感数值、方法与研究图，包含R94/R95及工程验证，不含试听音频。
- `SemanticSirenLab-native-v0.7.2-r1.zip`：附Java的原生启动器；首次运行`FirstSetup.cmd`重建检测Python及官方下载校验模型。Python虚拟环境不复制。
- 14预设目录未改变，继续复用已有`SemanticSirenLab-preset-audio-v0.7.0-14-scenes.zip`。音乐仍从本地寻找alexgrohl或自行导入，不重新下载和分发。

**源码冻结不等于已经验证压缩包。** 包的生成、CRC／隐私检查、源码与原生逐文件比对、实际原生首启结果，以父目录`DELIVERY_CHECK-v0.7.2.json`为准；该文件须明确验证通过才称交付完成。冻结后文档更新另保存在Git，不覆盖已冻结包。

迁移按根`MIGRATION.md`及原生包内安装入口执行，安装后可运行`TestSavedResults.cmd`和`TestSessionBridge.cmd`等针对性检查。新跨启动缓存是本地私有运行数据，不随源码迁移；模型／依赖或JRE变化需要重新生成匹配结果，这不是迁移失败。

本机受控GUI与数字音频验证不等于干净ThinkPad／实际耳机／人耳／麦克风／蓝牙／Spotify实播验证。仿真SPL、软件延迟与声学端到端延迟仍不同，不作为道路安全保障。

原生首次空白启动发现sim.idle仍写“默认静音”，与已允许低音量的实际复选框矛盾，现只修正中日英说明，JAR不变，不重新推理。首批source-v0.7.2.zip及原生image保留为候选历史，正式源码／原生改用r1；数据包不含该界面文字，数值不变，继续复用本轮data-v0.7.2.zip。

## 实际验证完成

三包已生成并CRC／隐私通过，5041个源码文件与原生r1逐字节一致，原生r1真实首启显示正确的低音量可选Mute和缺依赖／音源提示，无自动播放，正常关闭。完整文件大小／SHA在外部DELIVERY_CHECK-v0.7.2.json。最终验证文档晚于冻结c8ab18a，不改已发布候选字节；数据包保持冻结时真实数值和图，后来工程首启截图也在Git跟进记录中。
