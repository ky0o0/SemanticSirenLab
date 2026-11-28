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

## 13:59 JST续记（本轮仍持有租约）

- 阶段A已普通commit并私有同步：本地ff6f50660eb97cd207d2a3f4c44af0bdcf344899，远端865b0352f798a53d83453db5e30b079607c7e7d1；新范围、首次质量数据、四页截图和学习资料可远程查看。原历史保留、无强推。
- 48项Python已通过，research/verification/v04-unit48为真实补充日志。12配置完成，pipeline-extra-v04首轮相对路径在模型启动前失败，保留；修复后的pipeline-extra-v04-r1完成6配置。thread-quality-v04的21组1/2线程输出最大差0，默认CPU档未盲改。
- context-audit-v04的72条件完成。发现人工静音历史对部分短喇叭影响很大。priming-audit-v04的36行/9源reset控制逐样本回冷启动，但全零预填充与完整前置静音有8/9容差失败；priming-lookahead-v04补上最后历史窗口32帧实际前看后9/9通过（max2.146e-6）。两套失败/成功和源码都保留，原checkpoint/网络不变。
- 高斯/雨声背景输出能量也可能上升约8–11dB，不叫语义误报率，雨声目标缺席未经听审。数字零输出仍零不能证明现场无误报。详见原始CSV/controls和即将生成STATE_PERFORMANCE报告。
- 新增默认OFF的Test/Experiment文件人工静音历史选项；不用于Live，不是实际前史；计算成本与实际帧数单列且计入文件RTF。后台启动历史和最后32帧前看使用未改的官方predict。当前scripts/verify.py正在做52项+真实UI文件选择/Java冻结回归，日志work/v04-history-verify.log；结束前不要改源码。
- 后续等此回归：生成state/performance图表，检查文件历史默认不变；构建v0.4原生包（portable.ps1已参数化版本默认0.4.0）；阶段B commit/push、源/数据/原生包及SHA核验。
- 然后可启动scripts/long_extraction_v04.py新1/5/15/30分钟+2分钟CPU受控负载，共3180秒音频、4500秒总上限；--plan-only已实跑。用绝对脚本路径启动隐藏后台，先有本轮租约。只文件/静音，冻结JAR/6源/模型/输入SHA、2GiB自身RSS/1GiB可用内存守卫，停止只限自己子树。长测运行期间下一小时应因项目进程跳过修改；完成后再研究新的SNR/跨类别/多目标人工历史选择性，不能并发影响计时。
- 试听包/人工标签继续本机private-policy，未播放、未听审。截图原始编码JPEG已纠正扩展名.jpg，像素不变；13:24阶段截图尚未包含稍后新增历史选项，README已标注，后续更新新界面截图。

## 14:00 JST阶段B完成验证

52项冻结完整回归research/verification/20261128-135728 passed/source_unchanged/class61；原始model.py/39.pt未变。文件人工历史默认OFF、Live不使用；21线程对照最大差0，18配置完成，默认档保留。scripts/report_state_performance_v04.py已生成真实表/图与STATE_PERFORMANCE报告。下一步完成阶段B构件与同步，再启动extraction-long-v04（若已存在必须先读status/进程，不得重复）。长测期间不要并发AI/改冻结源。

## 17:42 JST本人“继续”后恢复

旧租约已过期，实际无相关进程、无长测目录、无新增执行日志；重新取得manual-v04-delivery-20261128-1743租约。没有把14:04到17:42当成已完成的无人值守实验，也不编造小时触发。52项已验证运行源码逐文件SHA仍一致，不重跑有效实验。

v0.4原生构件实际官方模型测试及窗口启动/正常关闭已通过，内置java.exe存在；追加2项打包隐私测试真实通过。新增独立数据包方法/来源清单与15份明确公开provenance JSON；9份冷启动源、6份状态控制源和57份当前运行源按原始字节保存于research/source-snapshots/v04-*（.gitattributes禁止归一化）。阶段包正在做最终ZIP/CRC/隐私/源码与字节码核验，后续只在核验通过后启动新长测。
17:50补充：初次原生ZIP因GUI烟测生成的app/.runtime/ui-settings.json被审计拒绝，未上传；本地文件已保留到work。新增scripts/package_native.py排除私有目录/现场实验和缓存、拒绝可见凭据/模型，3项补充回归通过。运行源码/已测字节码不变。重新生成三包后仅以DELIVERY_CHECK实际passed为准。
2026-11-28 17:54:43 JST已启动experiments/extraction-long-v04，有界53分钟音频（75分钟墙钟上限）。17:56确认1min siren已完成3181块、RTF0.4735、1次单块超预算、0丢块/队列超限/崩溃，正在horn-5min。项目进程实际存在，后续小时任务须避让，不能修改冻结源/另开AI实验。三阶段包已全部通过CRC/隐私/源码及46类字节码一致性，原生烟测私有设置已排除；归档源提交9183ef9，完整清单见research/delivery-v04-stage1.json及同级DELIVERY_CHECK/SHA。此次只是阶段交付，后续质量确认/UI截图/长测分析仍继续。
