"""Publish known-source numerical float control; local model files remain private."""
import argparse,csv,hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def copy(src,dst):
    dst.parent.mkdir(parents=True,exist_ok=True)
    if dst.exists():
        if sha(src)!=sha(dst):raise RuntimeError('Immutable prior export differs')
    else:shutil.copyfile(src,dst)
def main():
    p=argparse.ArgumentParser();p.add_argument('--run',type=Path,default=ROOT/'experiments/h5-float-control-v052');a=p.parse_args();folder=a.run.resolve();s=read(folder/'summary.json');v=read(folder/'provenance.json')
    if not s['complete'] or not read(folder/'research-policy.json')['public_export_allowed']:raise RuntimeError('Incomplete/unapproved study')
    known={c['id']:c for c in read(ROOT/'samples/dataset/manifest.json')['clips']}
    for c in read(folder/'sources.json'):
        if c['id'] not in known or c['sha256']!=known[c['id']]['sha256'] or sha(ROOT/c['file'])!=c['sha256']:raise RuntimeError('Source changed')
    if sha(ROOT/'vendor/yamnet/yamnet.h5')!=v['original_h5_sha256']:raise RuntimeError('Original weights changed')
    source=ROOT/'scripts/h5_float_control.py';snapshot=ROOT/'research/source-snapshots/v052-h5-float/scripts/h5_float_control.py'
    if snapshot.exists() and sha(snapshot)==v['script_sha256']:pass
    elif sha(source)==v['script_sha256']:copy(source,snapshot)
    else:raise RuntimeError('Measured study source not preserved')
    dest=ROOT/'research/data'/folder.name
    for name in ('summary.json','provenance.json','protocol.json','sources.json','windows.csv'):copy(folder/name,dest/name)
    with (folder/'windows.csv').open() as f:rows=list(csv.DictReader(f))
    if len(rows)!=s['windows']:raise RuntimeError('Window count differs from summary')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(1,2,figsize=(10,4),layout='constrained')
    for target in ('siren','horn'):axes[0].scatter([float(r['original_'+target]) for r in rows],[float(r['exported_'+target]) for r in rows],s=4,label=target)
    axes[0].plot([0,1],[0,1],'k--',lw=.6);axes[0].legend();axes[0].set(xlabel='Original Keras score',ylabel='Same-HDF5 float Lite score')
    keys=['original','compatible','exported'];axes[1].boxplot([[float(r[k+'_ms']) for r in rows] for k in keys]);axes[1].set_xticks([1,2,3],['Original Keras','Compatible Keras','Float Lite']);axes[1].set(ylabel='Predict wrapper (ms)');fig.savefig(ROOT/'research/figures/h5-float-control-v052.png',dpi=160);plt.close(fig)
    text='''# 同一官方HDF5的全浮点导出控制

先前官方移动样例资产732窗出现大分歧。本轮保持原始HDF5 SHA及官方网络参数不变，用官方提供的tflite_compatible前处理分支与SavedModel→Lite转换路径生成本地全浮点文件；不训练、不量化、不切换默认App。此文件是本项目本地编译产物，不能称官方直接发布的下载文件，也没有上传GitHub。

官方方法参考：[固定版本export.py第125–163行](https://github.com/tensorflow/models/blob/c14bf9ad91962cf189f9f58db2132c06247fcd53/research/audioset/yamnet/export.py#L125)。直接使用现有TensorFlow2.15.1 API，未为导出安装tensorflowjs/hub；输入固定15600、保留scores/embeddings/logmel三输出，不启用量化或优化配置。原始HDF5前后SHA均相同。

45原录音、44来源组、732窗；逐窗PCM SHA与前轮完全相同，CPU1线程，三个包装调用轮换顺序、各预热5次。全部521类绝对误差容差在推理前固定为1e-4。

|比较|全521最大绝对差|低于1e-4|两警告类0.35窗口判定变化|
|---|---:|---|---:|
'''
    for key,label in [('original_vs_compatible','原Keras / 兼容Keras'),('compatible_vs_exported','兼容Keras / 全浮点Lite'),('original_vs_exported','原Keras / 全浮点Lite')]:text+=f"|{label}|{s['all_521_max_abs_error'][key]:.9f}|{s['numerical_tolerance_passed'][key]}|{s['warning_threshold_035_window_changes'][key]}|\n"
    text+='\n|包装调用|均值/P50/P95/P99/最大 ms|\n|---|---|\n'
    for key in keys:
        t=s['wrapper_ms'][key];text+=f"|{key}|{t['mean']:.3f} / {t['p50']:.3f} / {t['p95']:.3f} / {t['p99']:.3f} / {t['max']:.3f}|\n"
    text+=f"\n原始权重SHA：{v['original_h5_sha256']}。本地导出{v['exported_model_bytes']:,}字节、转换{v['export_seconds']:.3f}s，生成文件SHA：{v['exported_model_sha256']}。结构另检为108个FLOAT32及8个INT32张量，无INT8张量或量化scale；INT32为形状/索引数据，不能说每个张量都是浮点。\n"
    text+='''
![实际数值及包装调用对照](../research/figures/h5-float-control-v052.png)

当前机器此批包装调用由约8.331降至5.017ms，不能外推ThinkPad或实际声音响应；同进程装载多个模型，不能据此计算独立进程RAM节省。前处理兼容分支和Lite数值转换在本数据上均过预先容差；不是所有未来输入的位级相等保证，阈值附近仍可能受微小数值差影响。也不意味着原模型短喇叭低分问题被解决。

由此可以排除“任何Lite执行都会造成先前0.968级大分歧”的笼统说法。前轮下载资产与当前HDF5的差异仍涉及模型资产/量化/导出版本等，不能只用此控制宣称已查明全部原因。保留前轮失败，不改容差，不编造哪一方更准确。

全部是分类分数，未生成音源分离音频。没有新独立听评或标签，不报准确率/漏报率/误报率；没有实体mic或播放。下一项在隔离LiteRT CPU环境测同一导出文件的目标分数、冷启动、RSS及协议，再决定是否提供实验性入口。

重现输入表/代码SHA和原始CSV见research/data/h5-float-control-v052及research/source-snapshots/v052-h5-float。模型/中间SavedModel只留.runtime，下载源、许可证边界继续沿用现有官方模型清单。
'''
    (ROOT/'docs/H5_FLOAT_CONTROL_V052.md').write_text(text,encoding='utf-8');print(json.dumps({'exported':folder.name,'windows':len(rows),'model_redistributed':False}))
if __name__=='__main__':main()
