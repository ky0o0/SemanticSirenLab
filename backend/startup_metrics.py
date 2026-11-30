"""Opt-in project-local startup measurements; no audio or device access."""
import os,json,time
from pathlib import Path

def write_startup_metrics(model,worker_start,imports_done):
    value=os.environ.get('LAB_STARTUP_METRICS_DIR')
    if not value:return
    root=Path(__file__).resolve().parents[1]
    folder=Path(value).resolve()
    if not folder.is_relative_to((root/'.runtime').resolve()):raise RuntimeError('Startup metrics must remain project-local')
    folder.mkdir(parents=True,exist_ok=True)
    import psutil
    process=psutil.Process()
    data={'pid':os.getpid(),'parent_pid':process.ppid(),'ancestor_pids':[p.pid for p in process.parents()[:4]],'worker_import_ms':(imports_done-worker_start)*1000,'worker_until_model_ready_ms':(time.perf_counter()-worker_start)*1000,'model':model.startup_timings,'rss_after_model_init_bytes':process.memory_info().rss,'scope':'Fresh Python process, existing constructor zero warmup; no recording or notification'}
    dest=folder/(str(os.getpid())+'.json');temp=dest.with_suffix('.partial')
    temp.write_text(json.dumps(data,indent=2)+'\n',encoding='utf8');temp.replace(dest)
