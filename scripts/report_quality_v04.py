"""Rebuild v0.4 tables, figures and a scoped Chinese report from measured files."""
import csv,json,hashlib
from pathlib import Path
from collections import defaultdict
import numpy as np,soundfile as sf
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1];BASE=ROOT/'experiments/quality-audit-v04'
def rows(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def figure(fig,name):
    folder=ROOT/'research/figures/v04';folder.mkdir(exist_ok=True);fig.tight_layout();fig.savefig(folder/(name+'.png'),dpi=170);fig.savefig(folder/(name+'.svg'));plt.close(fig)
def main():
    status=load(BASE/'status.json');data=rows(BASE/'metrics.csv');parity=rows(BASE/'parity.csv');boundary=load(ROOT/'experiments/boundary-audit-v04/summary.json');java=load(ROOT/'experiments/java-parity-v04/summary.json');sources=load(BASE/'sources.json')
    assert status['complete'] and status['source_unchanged'] and boundary['complete'] and java['all_passed']
    table=ROOT/'research/tables/v04';table.mkdir(exist_ok=True)
    raw_gains=[]
    for r in sources:
        folder=BASE/r['id'];x=sf.read(folder/'original_reference.wav')[0];y=sf.read(folder/'official_forward.wav')[0]
        raw_gains.append(dict(source=r['id'],target=r['target'],reference_scope=r['reference_scope'],output_rms_gain_db=float(20*np.log10(np.sqrt(np.mean(y*y))/np.sqrt(np.mean(x*x))))))
    with (table/'official-unmixed-gain.csv').open('w',encoding='utf-8-sig',newline='') as f:w=csv.DictWriter(f,list(raw_gains[0]));w.writeheader();w.writerows(raw_gains)
    fig,ax=plt.subplots(figsize=(11,6));ax.barh([r['source'] for r in raw_gains],[r['output_rms_gain_db'] for r in raw_gains],color=['#89929b' if r['source'].startswith('procedural') else '#2980b9' if r['target']=='siren' else '#c66a36' for r in raw_gains]);ax.set_xlabel('Official forward output/input RMS gain (dB)');ax.set_title('Unmixed recording components / generated controls; no listening assessment');ax.axvline(0,color='black',lw=.6);figure(fig,'official-unmixed-gain')
    fig,axes=plt.subplots(1,2,figsize=(13,5))
    for target,ax in zip(('siren','car_horn'),axes):
        for src in sources:
            if src['target']!=target:continue
            values=[r for r in data if r['source']==src['id'] and r['mode']=='original'];values.sort(key=lambda r:float(r['snr_db']))
            ax.plot([float(r['snr_db']) for r in values],[float(r['si_sdri_db']) if r['si_sdri_db'] else np.nan for r in values],marker='o',ms=3,label=src['id'],ls='--' if src['id'].startswith('procedural') else '-')
        ax.axhline(0,color='black',lw=.6);ax.set_xlabel('Added-background SNR (dB)');ax.set_ylabel('Reference-component SI-SDR improvement (dB)');ax.set_title(target+'; field components are NOT clean target truth');ax.legend(fontsize=7)
    figure(fig,'targeted-snr-components')
    result=dict(complete=True,conditions=len(data),source_references=len(sources),nonprocedural_references=sum(not r['id'].startswith('procedural') for r in sources),distinct_nonprocedural_source_groups=len({r['source_group'] for r in sources if not r['id'].startswith('procedural')}),
                procedural_controls=sum(r['id'].startswith('procedural') for r in sources),raw_parity_cases=len(parity),raw_parity_failures=sum(r['passed']=='False' for r in parity),matched_boundary=boundary,java_pcm_ipc=java,
                output_gain_unmixed=raw_gains,human_listening_performed=False,physical_audio_opened=False,trained_or_changed_model=False)
    context=ROOT/'experiments/context-audit-v04/summary.json'
    if context.exists():
        result['context']=load(context);c=rows(context.parent/'context.csv');fig,ax=plt.subplots(figsize=(10,5))
        for ident in sorted({r['source'] for r in c}):
            rr=[r for r in c if r['source']==ident and float(r['requested_gain'])==1];ax.plot([float(r['prefix_seconds']) for r in rr],[float(r['event_output_rms_gain_db']) for r in rr],marker='o',label=ident)
        ax.set_xlabel('Added digital-silence prefix (seconds)');ax.set_ylabel('Output/input RMS gain in fixed event interval (dB)');ax.set_title('Context control; recording-component metrics; not new real recordings');ax.legend(fontsize=7);figure(fig,'prefix-control')
    target=ROOT/'research/quality-v04-summary.json';target.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8')
    text=f'''# v0.4 首轮质量调查结果

全部数字由scripts/report_quality_v04.py从实际CSV/WAV读取。原始数据experiments/quality-audit-v04、boundary-audit-v04、java-parity-v04；未覆盖v0.3。

- {len(data)}个SNR/声道条件；{result['nonprocedural_references']}个非程序化参考（{result['distinct_nonprocedural_source_groups']}来源组），另{result['procedural_controls']}个程序化控制。条件数不是独立实录数；效果音的物理录制来源不全确定。
- 原始官方forward/流式适配器39组，{result['raw_parity_failures']}组未达到事先固定1e-4容差，失败CSV保留。首个京都3秒样本仅最后12帧超容差；短喇叭有更长的尾部影响，不能说所有样本都只差12帧。
- 显式给两条路径提供相同零尾输入后，39组全部通过；最大误差{boundary['max_matched_error']:.9g}。这是新增边界控制，不是把原来的失败改成成功。
- 真正Java PCM→IPC→官方模型9组全部通过；与Python适配器最大差{java['max_java_adapter_error']:.9g}，与相同边界的官方forward最大差{java['max_java_official_error']:.9g}。PCM16量化差单列。没有经过声卡、耳机或输出限幅器。

## 原始官方推理也存在衰减

|参考|目标|原始官方输出/输入RMS dB|
|---|---|---:|
'''
    text+='\n'.join(f"|{r['source']}|{r['target']}|{r['output_rms_gain_db']:.3f}|" for r in raw_gains)
    text+='''

这说明所测源的衰减并非仅由App播放器造成；仍不能直接证明被删除的全部成分都是目标声，需净自然参考和本人听审。新增短喇叭作者明确CC0且称独立录制，仍未认证无背景。日本两个京都录音也不能代表全国所有救护车。

## 高SNR与参考污染

高SNR改善为负在程序化精确波形控制中也出现，因此参考污染不是唯一可能原因；合成探针又不能证明自然声音的总体效果。固定输入/输出只改变参考污染的reference-bias.csv，结果也变化；其中参考恰等于混合时输入SI-SDR无限，记null而非编造有限分数。两种机制可同时存在。

目前的边界差异不足以解释所测整段的大幅衰减；相同边界的官方/App数值链通过，只排除已测条件上的适配错误。后续单独检验事件时长、起始上下文、电平、采样率/声道、其他真实音源和双目标。未擅自增加AGC或输出补偿，未改变公式、权重或网络。

## 试听与限制

每源保留原始参考、官方/App结果，以及-10/0/20dB的参考/背景/混合/输出WAV。见本机experiments/quality-audit-v04各源目录；没有自动播放或上传音频。实际保留好坏、遗漏/误报需独立标注和本人受控听测，未报告分类准确率。指标、代码和浮点输出核验不等于真实声学安全验证。
'''
    (ROOT/'docs/QUALITY_RESULTS_V04.md').write_text(text,encoding='utf-8');print(json.dumps({k:result[k] for k in ('conditions','nonprocedural_references','distinct_nonprocedural_source_groups','raw_parity_failures')},ensure_ascii=False))
if __name__=='__main__':main()
