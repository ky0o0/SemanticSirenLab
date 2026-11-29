"""Fixed existing-source traffic mixture. No AI imports, model-based selection or audio output."""
import hashlib, json, math
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

ROOT = Path(__file__).resolve().parents[1]

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def read(entry):
    path = ROOT / entry['file']
    if sha(path) != entry['sha256']:
        raise ValueError('Source digest mismatch: ' + entry['id'])
    x, rate = sf.read(path, dtype='float64', always_2d=True)
    if rate != 44100:
        g = math.gcd(rate, 44100)
        x = resample_poly(x, 44100//g, rate//g, axis=0)
    return np.repeat(x, 2, axis=1) if x.shape[1] == 1 else x

def rms(x):
    return np.sqrt(np.mean(x*x))

def loop(x, frames):
    # Deterministic 100ms overlap crossfade; preserve the rest of each recording.
    overlap = 4410
    result = x.copy()
    while len(result) < frames:
        fade = np.linspace(0, 1, overlap)[:, None]
        result[-overlap:] = result[-overlap:]*(1-fade) + x[:overlap]*fade
        result = np.concatenate((result, x[overlap:]), axis=0)
    return result[:frames]

def main():
    p = ROOT/'config/preset-audio.json'
    catalog = json.loads(p.read_text(encoding='utf-8'))
    entries = {e['id']: e for e in catalog['entries']}
    out = ROOT/'samples/city-warning-n80'
    out.mkdir(parents=True, exist_ok=True)
    target = out/'city-four-horn-excerpts.wav'
    if target.exists():
        raise FileExistsError('Preserve the registered scenario, do not regenerate over it')
    protocol = dict(seconds=45, sample_rate=44100, source_ids=['city','engine1','car_horn1','car_horn2'],
        city_loop_crossfade_ms=100, engine_rms_relative_city_db=-12,
        events=[dict(at_s=t, excerpt_s=d, component_snr_db=s, source_id=h) for t,d,s,h in
                [(6,.8,9,'car_horn1'), (16,1.4,5,'car_horn2'), (28,1.,11,'car_horn1'), (39,1.8,7,'car_horn2')]],
        crop_rule='First 25ms source-energy window above 20% of maximum window RMS; not an AI score',
        edge_fade_ms=8, selection_frozen_before_AI=True, new_downloads=0,
        human_listening_verified=False, independent_real_recordings=4,
        warning='Four inserted source excerpts, not four independently reviewed real horn events; city may contain other distant events or speech')
    method = ROOT/'research/data/city-n80';method.mkdir(parents=True, exist_ok=True)
    # Save the predetermined design before inspecting or processing the sources.
    (method/'protocol.json').write_text(json.dumps(protocol,indent=2)+'\n',encoding='utf-8')
    n=45*44100;city=loop(read(entries['city']),n);engine=loop(read(entries['engine1']),n)
    background=city+engine*(rms(city)/max(rms(engine),1e-12))*10**(-12/20)
    horn=np.zeros_like(background)
    for event in protocol['events']:
        x=read(entries[event['source_id']]);size=1102
        energy=np.array([rms(x[i:i+size]) for i in range(0,len(x),size)])
        start=int(np.flatnonzero(energy>=energy.max()*.2)[0])*size
        length=round(event['excerpt_s']*44100);clip=x[start:start+length].copy()
        if len(clip)<length:clip=np.pad(clip,((0,length-len(clip)),(0,0)))
        edge=353;clip[:edge]*=np.linspace(0,1,edge)[:,None];clip[-edge:]*=np.linspace(1,0,edge)[:,None]
        at=round(event['at_s']*44100);gain=rms(background[at:at+length])/max(rms(clip),1e-12)*10**(event['component_snr_db']/20)
        horn[at:at+length]+=clip*gain
        event.update(source_start_frame=start,source_frames_used=min(length,len(x)-start),applied_linear_gain=float(gain))
    common=min(1,.95/np.max(np.abs(background+horn)))
    for name,x in [('background.wav',background),('horn-component.wav',horn),('city-four-horn-excerpts.wav',background+horn)]:
        sf.write(out/name,x*common,44100,subtype='PCM_16')
    protocol.update(common_linear_scale=float(common),sha256=sha(target),frames=n,
        source_entries=[entries[k] for k in protocol['source_ids']])
    (method/'manifest.json').write_text(json.dumps(protocol,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    entry=dict(id='city_four_horns',file='samples/city-warning-n80/city-four-horn-excerpts.wav',
        name=['城市交通 · 4段喇叭人工混合','都市交通・4つのクラクション断片（人工混合）','Urban traffic · four inserted horn excerpts'],
        category=['交通 / 发动机 / 汽车喇叭','交通 / エンジン / クラクション','Traffic / engine / car horns'],
        purpose=['默认45秒；固定四个时刻与不同响度，观察真实AI响应；未做人工试听审核','既定45秒。異なる時刻と音量を固定し、実AI応答を比較。聴取評価は未実施','Default 45s: fixed varied times/levels before AI; human listening not verified'],
        kind='mixture',seconds=45.,sample_rate=44100,channels=2,sha256=sha(target),
        source_manifest='research/data/city-n80/manifest.json',source_id='city_four_horns',recipe='research/data/city-n80/protocol.json',
        license='Noncommercial research: ESC-50 CC BY-NC3.0 and individual attribution; city CC0',
        license_url='https://creativecommons.org/licenses/by-nc/3.0/',source_components=[entries[k] for k in protocol['source_ids']],event_labels_human_verified=False)
    catalog['entries']=[entry]+catalog['entries'];catalog['default_id']=entry['id']
    p.write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(created=True,seconds=45,inserted_excerpts=4,AI_calls=0,sha256=sha(target),presets=len(catalog['entries']))))

if __name__=='__main__':main()
