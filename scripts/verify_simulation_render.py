"""Inspect an existing real AI render, without inference or playback; no audio is published."""
import argparse,csv,hashlib,json
from pathlib import Path
import numpy as np
import soundfile as sf

def main():
    parser=argparse.ArgumentParser();parser.add_argument('directory',type=Path);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args();folder=args.directory
    meta=json.loads((folder/'render.json').read_text(encoding='utf-8'));rows=list(csv.DictReader((folder/'scores.csv').open(encoding='utf-8')))
    music,rate=sf.read(folder/'prepared-music.wav',dtype='int16',always_2d=True);result,out_rate=sf.read(folder/'processed-result.wav',dtype='int16',always_2d=True)
    assert rate==out_rate==44100 and music.shape[1]==result.shape[1]==2 and len(rows)==meta['windows']
    assert len(result)==meta['output_frames'] and max(int(r['skipped_windows']) for r in rows)==0
    assert all(int(r['decision_frame'])>=int(r['context_end_frame']) for r in rows)
    assert hashlib.sha256((folder/'prepared-music.wav').read_bytes()).hexdigest()==meta['music_sha256']
    assert hashlib.sha256((folder/'prepared-environment.wav').read_bytes()).hexdigest()==meta['environment_sha256']
    # Independent PCM observations at fixed intervals, outside any cue or attack/release.
    # These checks deliberately require the known 32-window Japanese fixture and defaults.
    assert meta['windows']==32 and meta['cues']==1 and meta['settings']['duck']==.5 and meta['settings']['confirm']==2
    assert float(rows[0]['siren_score'])>=.35 and float(rows[1]['siren_score'])>=.35 and meta['cue_frames']==[int(rows[1]['decision_frame'])]
    observed=[]
    for label,start,end,factor in [('before_confirmation',.2,1.2,1),('steady_warning',2,3,.5),('restored_after_EOF',20,21,1),('music_tail_retained',140,141,1)]:
        a,b=round(start*rate),round(end*rate);x=music[a:b].astype(np.float64);y=result[a:b].astype(np.float64);expected=np.floor(x*factor*meta['master_attenuation']+.5)
        error=float(np.abs(y-expected).max());projection=float(np.sum(x*y)/np.sum(x*x));assert error<=1,(label,error)
        observed.append(dict(interval=label,start_s=start,end_s=end,expected_relative_factor=factor,measured_projection=projection,expected_projection=factor*meta['master_attenuation'],maximum_error_pcm_lsb=error))
    cue_start=meta['cue_frames'][0];a=cue_start+round(.16*rate);b=cue_start+round(.22*rate)
    residual=result[a:b].astype(float)/meta['master_attenuation']-music[a:b].astype(float)*.5
    assert float(np.sqrt(np.mean(residual**2)))>500,'No actual independent cue energy in expected interval'
    model=np.array([float(r['model_ms']) for r in rows]);summary=dict(passed=True,scope='Existing GUI-produced real YAMNet scores and PCM; fixed known fixture, not detection accuracy or listening',windows=len(rows),cue_count=meta['cues'],output_seconds=len(result)/rate,master_attenuation=meta['master_attenuation'],model_ms=dict(mean=float(model.mean()),p50=float(np.percentile(model,50)),p95=float(np.percentile(model,95)),p99=float(np.percentile(model,99)),maximum=float(model.max())),pcm_checks=observed,independent_cue_residual_rms_pcm=float(np.sqrt(np.mean(residual**2))),new_inference_calls=0,physical_audio_opened=False,java_gain_logic_reimplemented=False)
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(summary,ensure_ascii=False))
if __name__=='__main__':main()
