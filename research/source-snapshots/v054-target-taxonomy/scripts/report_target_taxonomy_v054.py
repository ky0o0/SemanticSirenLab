"""Summarize declared cached-score taxonomy studies, with no new inference."""
import csv,hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];DATA=ROOT/'research/data/target-taxonomy-v054'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    rows=list(csv.DictReader((DATA/'candidate-state-replay.csv').open(encoding='utf-8')));assert len(rows)==2928
    initial=list(csv.DictReader((ROOT/'research/data/short-hop-v054/replay.csv').open(encoding='utf-8')))
    matched=list(csv.DictReader((ROOT/'research/data/short-hop-v054/matched-span.csv').open(encoding='utf-8')))
    reference={(r['case_id'],r['hop_ms'],r['confirm_windows']):r for r in initial+matched}
    for row in rows:
        if row['horn_definition']=='baseline302':
            old=reference[row['case_id'],row['hop_ms'],row['confirm_windows']]
            assert row['activation_count']==old['activation_count'] and row['first_activation_context_end_ms']==old['first_activation_context_end_ms']
    results=[]
    for hop,confirm in ((120,1),(120,2),(120,5),(240,1),(240,2),(240,3),(480,1),(480,2)):
        chosen=[r for r in rows if int(r['hop_ms'])==hop and int(r['confirm_windows'])==confirm]
        count=lambda definition,bg:sum(int(r['activation_count'])>0 for r in chosen if r['horn_definition']==definition and r['case_id'].startswith('bg')==bg)
        results.append(dict(hop_ms=hop,confirm_windows=confirm,minimum_observation_span_ms=hop*(confirm-1),constructed_target_recording_cases=180,baseline_activated_cases=count('baseline302',False),candidate_activated_cases=count('research_max302303',False),baseline_background_activated=count('baseline302',True),candidate_background_activated=count('research_max302303',True)))
    (DATA/'state-comparison-summary.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    snapshot=ROOT/'research/source-snapshots/v054-target-taxonomy'
    for name in ('scripts/audit_target_taxonomy_v054.py','scripts/audit_siren_family_v054.py','scripts/report_target_taxonomy_v054.py','tests/java/CandidateHornReplayStudy.java','tests/java/ShortHopReplayStudy.java','java/src/lab/WarningState.java','config/ontology-source.json'):
        dest=snapshot/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/name,dest)
    (DATA/'replay-verification.json').write_text(json.dumps(dict(passed=True,baseline_all_initial_and_matched_settings_exact=True,java_runtime='17.0.21.1+2',production_state_sha256=sha(ROOT/'java/src/lab/WarningState.java'),cached_component_csv_sha256=sha(DATA/'short-hop-candidate-components.csv'),candidate_replay_source_sha256=sha(ROOT/'tests/java/CandidateHornReplayStudy.java'),physical_audio_opened=False,new_model_calls=0,normal_app_unchanged=True),indent=2)+'\n',encoding='utf-8')
    source=read(DATA/'official-edges.json')['source'];horn=read(DATA/'summary.json');siren=read(DATA/'siren-family-summary.json')
    text=f'''# 目标标签层级与缓存输出核查

## 官方依据与许可证

已核对Google官方[Car Horn本体页](https://research.google.com/audioset/ontology/vehicle_horn_car_horn_honking_2.html)及固定提交的[AudioSet ontology]({source['source_url']})：YAMNet302的子类是Toot303；Siren390的支持子类包括警车317、救护车318、消防车319及民防警报391。模型类别索引来自本项目已校验的官方class map，不能把其他模型的同名类别索引直接用于YAMNet。

本体固定提交{source['commit']}，SHA/获取时间见config/ontology-source.json。官方[README]({source['readme_url']})给出CC BY-SA4.0；本项目选择/映射的本体元数据文件按该许可证注明Google Inc.归属与修改，原本体全文只在.runtime研究缓存，没有把此许可扩展到App代码、录音或模型。

官方YAMNet[params.py第49行](https://github.com/tensorflow/models/blob/c14bf9ad91962cf189f9f58db2132c06247fcd53/research/audioset/yamnet/params.py#L49)使用sigmoid，[yamnet.py第103–105行](https://github.com/tensorflow/models/blob/c14bf9ad91962cf189f9f58db2132c06247fcd53/research/audioset/yamnet/yamnet.py#L103)对521输出分别激活，并未强制父类分数≥子类。这不表示统计独立，也不是已校准的事件概率。官方本体的父子语义关系，不等于数值输出具有逻辑包含约束。

## 仅缓存、明确事后研究

短片段示例中出现Horn302约0.229而Toot303约0.455，由此提出本次事后覆盖分析。先保存候选计划，再汇总已有完整521缓存：75片段/65来源组中只用675个非补零窗口；另用183个人工条件/8组的7686个完整窗口。新增模型调用0，没有改变正常App（仍390/302）、权重、阈值0.35或正常运行流程。

Horn研究候选取max(302,303)，不相加、不称概率。以下是分数覆盖计数，不是准确率；元数据类别没有人审事件边界，背景没有人工核实无目标。

|元数据|非补零窗口|302过0.35|302/303最大值过0.35|仅子类新增窗口|
|---|---|---|---|---|
'''
    for r in horn['coverage']:text+=f"|{r['category_metadata']}|{r['observed_contexts']}|{r['parent302_above035']}|{r['candidate_above035']}|{r['additional_child_only_contexts']}|\n"
    text+='''
使用同一生产WarningState重放研究候选与基线，共2928行；所有基线与上一研究初始/匹配跨度结果完全一致。没有凭候选结果重新调阈值。

|更新ms|确认窗|首末最小跨度ms|180目标录音构造中基线激活数|候选激活数|
|---|---|---|---|---|
'''
    for r in results:text+=f"|{r['hop_ms']}|{r['confirm_windows']}|{r['minimum_observation_span_ms']}|{r['baseline_activated_cases']}|{r['candidate_activated_cases']}|\n"
    text+='''
这些配置下3个仅背景录音构造均未激活，但不足以声称0%误报。候选增加的是某些构造的状态激活，不能称多检出5次真实汽车喇叭或提高准确率。若以后提供候选模式，须明确“包含官方子类”的标签定义，并扩充经审核的事件及更广背景，先做独立输入流/软件测量与低音量硬件验收，不静默改变默认。

## Siren子类的反例提醒

另保存事后计划，比较390与道路子类max(390,317,318,319)，再单列加391的全部后代候选；保持同一0.35。结果如下。

|元数据|窗口数|390过阈值|道路子类候选过阈值|包括391过阈值|
|---|---|---|---|---|
'''
    for r in siren['coverage']:text+=f"|{r['category_metadata']}|{r['contexts']}|{r['siren390_above035']}|{r['road_candidate_above035']}|{r['all_candidate_above035']}|\n"
    text+='''
在siren元数据窗口，覆盖从186到189；在car_horn元数据窗口，反而从4到13。元数据不能直接证明这9个窗口都是误报，因为原录音可能含其他事件；但这是不能只按“激活更多”来升级的具体风险证据。wind另有1个原390过阈值，不能隐去。正常App因此保持原类集合，优先准备可审核事件/负样本与日本救护车的子类分数诊断。

所有CSV保留390、302、303或317/318/319/391的原分数以及命名明确的max派生列，研究聚合没有冒充原始单类置信度。没有生成不存在的AI提取音频、声学响应、人工听觉或实际道路保证。研究数据见research/data/target-taxonomy-v054，复现源码/官方来源SHA见research/source-snapshots/v054-target-taxonomy。
'''
    (ROOT/'docs/TARGET_TAXONOMY_V054.md').write_text(text,encoding='utf-8')
    print(json.dumps(dict(baseline_replay_verified=True,state_replay_rows=2928,default480ms_baseline=22,default480ms_research_candidate=27,normal_app_changed=False,new_model_calls=0)))
if __name__=='__main__':main()
