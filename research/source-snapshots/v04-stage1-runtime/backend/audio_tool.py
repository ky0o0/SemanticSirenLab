"""Test页导入：不加载模型、不播放，生成真实波形和频谱数据。"""
import argparse,json
from pathlib import Path
import numpy as np
import soundfile as sf
from model import RATE
from validate import read_audio
from experiment import canonical,analysis
def main():
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('output',type=Path);args=p.parse_args()
    info=sf.info(args.input)
    if info.duration>600:raise ValueError('Maximum interactive preview length is 10 minutes')
    x,sr=read_audio(args.input);x=canonical(x);args.output.mkdir(parents=True,exist_ok=True)
    sf.write(args.output/'input.wav',x,RATE,subtype='PCM_16')
    data=analysis(x,x);data.pop('output_envelope');data.pop('output_spectrum');data.update(source_rate=sr,source_channels=info.channels,source_seconds=info.duration,input_file=str(args.input.resolve()))
    (args.output/'analysis.json').write_text(json.dumps(data),encoding='utf-8')
    print('RESULT_DIR='+str(args.output.resolve()))
if __name__=='__main__':main()
