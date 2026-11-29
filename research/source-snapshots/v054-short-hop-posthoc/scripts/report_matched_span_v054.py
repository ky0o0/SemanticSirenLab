"""Post-hoc cached-score analysis, explicitly separate from the frozen initial protocol."""
import csv,hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];RUN=ROOT/'experiments/short-hop-v054';PUBLIC=ROOT/'research/data/short-hop-v054'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def main():
    import numpy as np
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plan=read(RUN/'matched-span-posthoc-plan.json');assert plan['fixed_before_matched_results'] and plan['no_new_inference']
    rows=list(csv.DictReader((RUN/'matched-span.csv').open(encoding='utf-8')));assert len(rows)==549
    original=list(csv.DictReader((RUN/'replay.csv').open(encoding='utf-8')));baseline={r['case_id']:r for r in original if r['hop_ms']=='480' and r['confirm_windows']=='2'}
    assert all(r['activation_count']==baseline[r['case_id']]['activation_count'] and r['first_activation_context_end_ms']==baseline[r['case_id']]['first_activation_context_end_ms'] for r in rows if r['hop_ms']=='480')
    target=PUBLIC/'matched-span.csv'
    if target.exists():assert target.read_bytes()==(RUN/'matched-span.csv').read_bytes()
    else:shutil.copyfile(RUN/'matched-span.csv',target)
    summary=[]
    for hop,confirm in ((120,5),(240,3),(480,2)):
        selected=[r for r in rows if int(r['hop_ms'])==hop and not r['case_id'].startswith('bg')];delays=[int(r['first_minus_scheduled_insertion_ms']) for r in selected if r['first_minus_scheduled_insertion_ms']!='']
        summary.append(dict(hop_ms=hop,confirm_windows=confirm,minimum_observation_span_ms=480,constructed_cases=180,activated_cases=sum(int(r['activation_count'])>0 for r in selected),no_activation_cases=sum(int(r['activation_count'])==0 for r in selected),context_delay_p50_ms=float(np.median(delays)) if delays else None,context_delay_p95_ms=float(np.percentile(delays,95)) if delays else None))
    write(PUBLIC/'matched-span-summary.json',summary)
    snapshot=ROOT/'research/source-snapshots/v054-short-hop-posthoc';snapshot.mkdir(parents=True,exist_ok=True)
    for name in ('tests/java/MatchedSpanReplayStudy.java','tests/java/ShortHopReplayStudy.java','scripts/report_short_hop_v054.py','scripts/report_matched_span_v054.py'):
        dest=snapshot/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/name,dest)
    # Diagnose existing full-source cache without a single new model call. Exclude padded window.
    sources=read(RUN/'sources.json')['targets'];diagnostics=[]
    for i,source in enumerate(sources):
        cache=ROOT/'experiments/new-source-float-v053/checkpoints'/(source['id']+'.npz')
        with np.load(cache,allow_pickle=False) as saved:
            assert str(saved['source_sha256'])==source['sha256'];metadata=json.loads(str(saved['rows_json']));valid=np.array([r['artificial_zero_frames']==0 for r in metadata]);original_scores=saved['litert'][valid]
            with np.load(RUN/'checkpoints'/f'h{i}-b0-d960-s15.npz',allow_pickle=False) as short:
                diagnostics.append(dict(target_index=i,source_group=source['source_group'],source_sha256=source['sha256'],prior_fullsource_checkpoint_sha256=sha(cache),prior_fullsource_nonpadded_contexts=int(valid.sum()),prior_fullsource480ms_max_horn=float(original_scores[:,302].max()),artificial960ms_engine15db_120msgrid_max_horn=float(short['scores'][:,302].max()),prior_fullsource_max_toot303=float(original_scores[:,303].max()),scope='Descriptive reuse; different context grids, crop/mix/level and background. Not matched causal proof or semantic accuracy'))
    write(PUBLIC/'fullsource-cache-diagnostic.json',diagnostics)
    write(PUBLIC/'execution-notes.json',dict(preflight_cases=4,remaining_cases_second_session=179,model_sessions=2,threads_per_model=1,window_contexts=7686,source_groups=8,offline_batch_not_isolated_machine=True,no_parallel_model_job_started=True,posthoc_new_model_calls=0,default_app_changed=False,measured_script_sha256=sha(ROOT/'scripts/short_hop_study_v054.py'),initial_java_replay_sha256=sha(ROOT/'tests/java/ShortHopReplayStudy.java'),posthoc_java_sha256=sha(ROOT/'tests/java/MatchedSpanReplayStudy.java'),production_warning_state_sha256=sha(ROOT/'java/src/lab/WarningState.java'),app_jar_sha256=sha(ROOT/'build/SemanticSirenLab.jar'),cached_windows_csv_sha256=sha(RUN/'windows.csv')))
    # Preserve the initial figure, then show the major confirmation-span confound together.
    figures=ROOT/'research/figures';old=figures/'short-hop-v054-fixed-count-only.png'
    if not old.exists():shutil.copyfile(figures/'short-hop-v054.png',old)
    initial=list(csv.DictReader((PUBLIC/'configuration-summary.csv').open(encoding='utf-8')))
    fig,axes=plt.subplots(1,2,figsize=(11,4.5))
    for confirm,color in ((1,'#0085c9'),(2,'#d68120')):
        selected=[r for r in initial if int(r['confirm_windows'])==confirm];axes[0].plot([int(r['hop_ms']) for r in selected],[int(r['activated_cases']) for r in selected],'o-',label=f'Fixed confirm {confirm}',color=color)
    axes[0].plot([r['hop_ms'] for r in summary],[r['activated_cases'] for r in summary],'s--',label='Matched480ms span (post-hoc)',color='#428347');axes[0].set(xlabel='Context hop (ms)',ylabel='Constructed cases with activation (count)',title='180 constructions /5 horn source groups',ylim=(0,65));axes[0].set_xticks([120,240,480]);axes[0].legend(fontsize=8);axes[0].grid(alpha=.2)
    selected=[r for r in initial if int(r['confirm_windows'])==1];axes[1].bar([r['hop_ms'] for r in selected],[float(r['nominal_model_budget_mean']) for r in selected],color='#0085c9');axes[1].set(xlabel='Context hop (ms)',ylabel='Measured subset model time /6s',title='Nominal offline budget; excludes App /IO');fig.suptitle('Same cached scores; no reviewed events, accuracy or acoustic latency');fig.tight_layout();fig.savefig(figures/'short-hop-v054.png',dpi=180);plt.close(fig)
    doc=ROOT/'docs/SHORT_HOP_V054.md';text=doc.read_text(encoding='utf-8').split('\n## 事后匹配观察跨度的实际结果')[0]
    text+='\n## 事后匹配观察跨度的实际结果\n\n此扩展在初始结果之后提出，计划先于匹配结果写入，并非原始预注册的一部分。复用完全相同缓存，没有重新调用AI。\n\n|更新ms|确认窗|最小首末观察跨度ms|180构造中激活数|未激活数|上下文延迟P50/P95ms|\n|---|---|---|---|---|---|\n'
    for r in summary:text+=f"|{r['hop_ms']}|{r['confirm_windows']}|480|{r['activated_cases']}|{r['no_activation_cases']}|{r['context_delay_p50_ms']}/{r['context_delay_p95_ms']}|\n"
    text+='''
按固定2窗看到的45（120ms）对22（480ms），在匹配首末观察跨度后变为24对22；240ms×3为26。这个对照表明初始差距有很大部分与确认时间条件改变同时发生，不能称检测准确率翻倍。五个目标来源上的小计不足以证明240ms更好；中间检查数和高度重叠上下文仍不同，没有人工负样本或统计独立性，默认App保持480ms×2。

fullsource-cache-diagnostic.json还复用了先前75源研究中的相同5条原录音完整521缓存，严格排除补零尾窗，记录未裁剪5s的Horn/Toot分数与人工960ms混合的对照。原始网格/混合/电平不同，这是定位线索，不能作单因素因果证明。某些Horn302未过阈值时Toot303较高，属于分类标签/上下文的进一步研究线索；未擅自将Toot并入正常警告类，也未只为提高激活数调整阈值。先核查官方标签语义、真实来源和更充分背景，之后才能评价是否扩展Car Horn定义。
'''
    doc.write_text(text,encoding='utf-8');print(json.dumps(dict(posthoc_activation_counts=[r['activated_cases'] for r in summary],same480ms_baseline_exact=True,new_model_calls=0,fullsource_diagnostics=5)))
if __name__=='__main__':main()
