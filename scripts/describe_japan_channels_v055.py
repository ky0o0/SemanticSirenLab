"""Interpret paired measured CSVs without additional model inference or labels."""
import csv,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];DATA=ROOT/'research/data/japan-input-v055'
def main():
    rows=list(csv.DictReader((DATA/'windows.csv').open(encoding='utf-8')));channels=json.loads((DATA/'channels.json').read_text(encoding='utf-8'));descriptions=[]
    for info in channels:
        source=info['source_id'];raw={r['input_end_frame']:r for r in rows if r['source_id']==source and r['mode']=='legacy_reference'};app=[r for r in rows if r['source_id']==source and r['mode']=='app_stereo_mean' and int(r['artificial_padding_frames'])==0]
        descriptions.append(dict(source_id=source,paired_nonpadded_windows=len(app),raw_to_app_max_abs_siren390=max(abs(float(r['siren390'])-float(raw[r['input_end_frame']]['siren390'])) for r in app),raw_to_app_max_abs_ambulance318=max(abs(float(r['ambulance318'])-float(raw[r['input_end_frame']]['ambulance318'])) for r in app),siren035_decisions_changed=sum((float(r['siren390'])>=.35)!=(float(raw[r['input_end_frame']]['siren390'])>=.35) for r in app),police_score_above_ambulance_and035=sum(float(r['police317'])>float(r['ambulance318']) and float(r['police317'])>=.35 for r in app),mean_rms_relative_equal_power_channels_db=20*math.log10(info['mean_rms']/math.sqrt((info['left_rms']**2+info['right_rms']**2)/2)),scope='Descriptive same-source output/electric amplitude differences; not event accuracy, perceptual quality, verified subtype or future physical mic effect'))
    (DATA/'paired-channel-interpretation.json').write_text(json.dumps(descriptions,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    p=ROOT/'docs/JAPAN_INPUT_V055.md';text=p.read_text(encoding='utf-8').split('\n## 对本次数据的有限解释')[0]
    text+='\n## 对本次数据的有限解释\n\n|来源|匹配未补零窗|原始→App390最大绝对差|318最大绝对差|390阈值判定改变数|317高于318且过0.35的窗|均值相对等功率双声道RMS变化dB|\n|---|---|---|---|---|---|---|\n'
    for r in descriptions:text+=f"|{r['source_id']}|{r['paired_nonpadded_windows']}|{r['raw_to_app_max_abs_siren390']:.6f}|{r['raw_to_app_max_abs_ambulance318']:.6f}|{r['siren035_decisions_changed']}|{r['police_score_above_ambulance_and035']}|{r['mean_rms_relative_equal_power_channels_db']:.3f}|\n"
    text+='''
三条录音中，当前导入与旧原始处理的390阈值判定均未改变；结合实际Java窗口SHA一致，这没有显示出粗大的导入/通信路径错误，但不证明所有文件或实体捕获都正确。不同声道的分数确实不同，并没有某一侧在三条中始终更好，RMS变化也不是知觉质量或警笛保留率。

作者描述为日本救护车的录音中，也可出现警车317分数比救护车318更高。模型输出是多标签分数，不能当成经校准的车型判定；仅用318替代通用390会在本次片段降低阈值覆盖，不能因此宣布来源错误或已证明地域偏差。需要更多独立来源、可靠事件审核与明确实验设计再研究泛化，当前正常警告类保持390/302。
'''
    p.write_text(text,encoding='utf-8');print(json.dumps(descriptions,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
