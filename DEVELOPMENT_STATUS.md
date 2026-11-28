# v0.4 四天开发状态

2026-11-28 13:11 JST手动恢复；以最新TASK_SPEC为准。主项目沿用027c8ff2；v0.3有效成果和音频/模型/历史不变，旧快照docs/archive-v03。

- 新范围仅警笛/汽车喇叭，铃与YAMNet退役于正常流程；旧成果保留。
- automation semanticsirenlab由应用API重新创建ACTIVE，每小时，截止2026-12-02 13:11 JST。休眠/离线/额度不足不能保证执行。
- 本轮租约manual-v04-quality-20261128；先改范围并回归，再做官方一致性/污染敏感性与真实源对照。
- 质量首轮完成：experiments/quality-audit-v04的156条件、13参考（11非程序化+2合成）与39原始forward对照；18原始容差失败保留。boundary-audit-v04显式同补尾39组全通过（max2.369e-6）；java-parity-v04实际PCM/IPC9组全通过（Java/adapter零差、vs官方max3.600e-7）。部分官方原始喇叭仍强衰减；尚不能归因所有场景。详见docs/QUALITY_RESULTS_V04。
- 无人值守静音、不采集麦克风、不打开输出，CPU与官方39.pt不变。

恢复：先guard status，有其他有效租约或相关进程则跳过；无冲突取得自己的租约后按TASK_QUEUE推进。批处理看summary/status，不读全量CSV；旧有效长测/矩阵不重跑。

## 13:41 JST检查点（本轮仍在执行，非定时触发）

- S4正常Live/Test/Experiment/worker benchmark无YAMNet；root AuxSetup已退役，PortableSetup不装辅助环境。旧源docs/archive-v03，旧环境/结果保留。批量入口也不再无条件加载分类器；482历史条件子集只含siren/horn；8条件冒烟通过，禁止无意义重跑482/726。
- research/verification/20261128-133326：47 Python+Java/UI完整冻结通过、class61。133110期间新增context脚本导致冻结失败，尽管测试本身退出0，仍明确无效，未算通过；132850/131735是之前有效阶段记录。
- 新增resume修复：按executed_case_ids尊重smoke/limit实际请求范围，8完成0待补；测试新增1项，待当前性能结束后跑48项全集。旧726 plan-only仍已完成，不加载模型。
- 12个提取配置paced测试正在experiments/pipeline-profiles-v04运行，冻结专用JAR/worker源，不得修改这些文件或并发另一AI实验。结束后当前串行作业自动运行context-audit-v04（72条件）和报告。看suite-status/status、work中v04-profiles/context日志摘要；不要重复启动。
- 下一步等当前作业完成后，profile_extra_v04增加416/1、832/1、1664/2单/双目标6配置，再thread_quality_v04检查1vs2线程数值一致性；看数据再决定默认档，不先改配置。
- 本机试听包已生成：同级SemanticSirenLab-listening-v04-local.zip，10对/8来源，空白标签、随机顺序、揭盲key、许可与SHA；禁止自动播放/上传，experiments/listening-v04有private research-policy，未来人工笔记不自动导出。
- 四页真实中文深色窗口截图research/screenshots-v04，逐张核隐私；Test仅导入真实波形、Live空闲、Results历史，README明确。界面日志与文件标签已隐藏用户路径，原始记录保留。后续刷新最新矩阵标签/其他语言/提取后截图。
- 中文Python/Java入门与代码讲解、架构Mermaid、Windows有线/蓝牙与音乐共存官方资料、日文研究稿已写；均不声称真实声卡/耳机/听审通过。
- 本轮尚未发布v0.4原生包，旧v0.3包不是新范围。待默认档/回归、研究导出、普通commit/既有私有快照push后生成v0.4阶段包。每小时自动任务ACTIVE，12月2日13:11截止；不能保证电脑休眠/离线/额度不足时执行。
