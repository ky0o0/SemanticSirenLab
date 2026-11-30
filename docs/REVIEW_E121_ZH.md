# E121：确认集缺口、两目标审核材料与来源复核

本阶段没有训练模型或报告新的准确率。已把现有24段URTSED训练域录音及3段日本实地录音整理成27个来源组、54条两目标待审核记录；54条均为pending，人工审核0，确认集来源0。这个结果说明当前不能从它们计算可靠的事件检出率／漏报率／误报率。

## 为什么不再把现有片段叫作新测试集

24段URTSED已经参与E119模型探索，3段日本源已参与多个旧实验。训练／验证／测试隔离必须以原始录音来源或录制会话分组；把同录音裁成多个窗口、变SNR或重新混音，不会产生新的独立来源。E115的13条测试片段仅对当次小头训练保持隔离，已经不是项目层面的未见确认集。原预训练语料与公开音源可能重叠，这一点仍未知。

材料位置：`research/data/review-e121/sources.json`与`reviews-PENDING.csv`。作者原始类别留在来源表，不进入审核答案；不带模型分数。URTSED的HN／AL是宽泛标签，不能自动当作Car Horn／Siren真值，其他类也不能自动当作无目标。日本来源的作者说明及许可保留旧数据登记，不伪造干净参考或新音源。

## 可执行的审核门禁

`scripts/review_gate_e121.py`检查两个目标是否齐全、源SHA是否相同、是否把同一来源分到不同角色，以及是否把相同音频字节换ID冒充另一来源。已参与探索或曝光未知的源，不能声明为新的confirmatory_test。pending不允许填入二元答案；uncertain保留未知，不能当作负样本；verified声明要求完整片段审核、审核者、时间与协议。

这只是检查声明的一致性，不能证明有人真的听过；通过门禁也不等于拥有事件真值。需要本人在室内低音量审核，自动任务不播放。警笛、机动车喇叭分别审核；警报器、自行车／铁路信号或听不清的声音保留uncertain。没有完整审核时不能声明整个背景片段无目标。

事件响应评价还需要独立的onset／offset和边界不确定区间、匹配规则、缺失上下文、尾部截断与重叠事件规则。本材料只准备片段存在性审核，未把片段标签伪装成事件时间标签，也没有新增检测准确率计算器。

原方法与代码以1b21af8提交后才生成材料和执行审核。10个合成结构／异常测试通过，包含跨角色来源、相同字节换组、SHA变化、待审核偷填答案、未知强转负样本、缺少目标及旧自行车目标混入。合成测试不是10条真实声音。冻结源码快照独立执行后，两份材料与原输出逐字节一致。原有第三类历史标注文件保持原样，本次流程只接受Siren／Car Horn。

运行示例：

```text
python scripts/review_gate_e121.py --sources research/data/review-e121/sources.json --reviews research/data/review-e121/reviews-PENDING.csv --output .runtime/review-new-audit.json
python -m unittest discover -s tests -p test_review_gate_e121.py
```

审查器不播放音频、不载入模型；已有输出拒绝覆盖。生成器固定原协议哈希且拒绝覆盖材料；精确原输入在`research/source-snapshots/review-e121`，Git行尾不同可从该快照独立重现，不能改原协议哈希来绕过。

## 新公开来源核查与没有下载的理由

本次检索后实际读取了[Figshare作者记录v2的API](https://api.figshare.com/v2/articles/19291472/versions/2)：其声明许可为CC0，两份音频ZIP分别1,086,241,971和1,208,215,622字节。仅保存元数据及其SHA，没有下载2.29GB音频、运行模型或上传音频。作者的[项目说明](https://github.com/tabarkarajab/Large-Scale-Audio-dataset)描述在医院附近及交通街道采集；记录描述还提到多种资源。现有元数据不足以确认每段的原录音会话分组，也没有日本来源依据。它可作为后续来源审查候选，不能先随机分裁片就宣称来源隔离成立。

其他线索同样没有绕过许可与独立性问题：[sireNNet作者记录](https://data.mendeley.com/datasets/j4ydzzv4kb/1)声明CC BY4.0，但仅提供最终增强数据且原始材料需联系作者，不能据此确认变体跨split无泄漏；[KineScaper_EV当前作者说明](https://github.com/StefanoGiacomelli/e2panns/blob/main/datasets/KineScaper_EV/README.md)的许可仍标TODO，暂不取音频。已知[RSC作者数据](https://github.com/jakobabesser/regional_siren_classification_dataset)因版权只给视频标识，保持旧决定，不自动抓取。没有把这些线索当作已新增、已许可审核完毕的录音。

网页工具访问部分页面失败，随后Figshare公开API的有界元数据请求成功；失败状态不表示许可不存在。来源许可和分组是两个不同问题：有下载许可仍需要核对独立来源、标签粒度及原训练语料重叠。公开Git只备份元数据、代码及待审表，不包含录音。

## 接续工作

真实标签与听评仍待本人，当前不能独立补写答案。继续可独立做的工作应优先为新来源的会话分组、已有研究的未决机制设计可区分控制，或修复有证据的实时异常；不再次训练同一小头，也不把旧日本录音包装成新确认集。App仍是D111b的0.9.1／81ddb6fe，不为本次方法材料重复跑GUI或打包。
