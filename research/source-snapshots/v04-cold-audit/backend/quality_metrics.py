"""Fixed, channel-wise intrusive metrics. No automatic alignment or gain compensation.

Field recordings remain recording-component references, never clean target truth.
Silent references/estimates yield null where SI-SDR is undefined.
"""
import numpy as np
from scipy.signal import correlate, correlation_lags

def si_sdr(estimate, reference):
    e,r=np.asarray(estimate,dtype=np.float64),np.asarray(reference,dtype=np.float64)
    if e.shape!=r.shape or e.ndim!=2 or not np.isfinite(e).all() or not np.isfinite(r).all():raise ValueError('Expected matched finite [frames, channels] arrays')
    values=[]
    for p,t in zip(e.T,r.T):
        p=p-p.mean();t=t-t.mean();energy=float(t@t)
        if energy<1e-20 or p@p<1e-20:return None
        projected=t*float(p@t)/energy;num=float(projected@projected);den=float((p-projected)@(p-projected))
        # Exact zero residual is infinite, represented as null in strict JSON.
        if num<=0 or den<=1e-30:return None
        values.append(10*np.log10(num/den))
    return float(np.mean(values))

def snr(estimate,reference):
    e,r=np.asarray(estimate,dtype=np.float64),np.asarray(reference,dtype=np.float64)
    if e.shape!=r.shape:raise ValueError('Shape mismatch')
    energy=float(np.sum(r*r));error=float(np.sum((e-r)**2))
    return float(10*np.log10(energy/error)) if energy>1e-20 and error>1e-30 else None

def compare(estimate,mixture,reference,noise):
    before,after=si_sdr(mixture,reference),si_sdr(estimate,reference)
    sin,sout=snr(mixture,reference),snr(estimate,reference)
    t,n,y=(x.astype(np.float64).reshape(-1) for x in (reference,noise,estimate))
    basis=np.stack([t,n],axis=1);condition=float(np.linalg.cond(basis))
    gains=np.linalg.lstsq(basis,y,rcond=None)[0] if np.linalg.matrix_rank(basis)==2 else None
    def db(x):return float(20*np.log10(abs(x))) if abs(x)>1e-20 else None
    return dict(si_sdr_input_db=before,si_sdr_output_db=after,si_sdri_db=after-before if before is not None and after is not None else None,
                snr_input_db=sin,snr_output_db=sout,snr_improvement_db=sout-sin if sin is not None and sout is not None else None,
                target_projection_gain_db=db(gains[0]) if gains is not None else None,added_background_projection_suppression_db=-db(gains[1]) if gains is not None and db(gains[1]) is not None else None,
                projected_target_energy_ratio=float(gains[0]**2) if gains is not None else None,projection_condition=condition if np.isfinite(condition) else None,
                projection_note='Two-source least-squares diagnostic; correlated field components/nonlinear model prevent causal interpretation',alignment_applied_frames=0)

def diagnostic_lag(estimate,reference,max_frames=441):
    # Diagnostic only; not applied to primary scores. A wrong/weak output can peak spuriously.
    e=estimate[:,0].astype(np.float64);r=reference[:,0].astype(np.float64)
    if np.linalg.norm(e)<1e-10 or np.linalg.norm(r)<1e-10:return None
    c=correlate(e-e.mean(),r-r.mean(),mode='full',method='fft');lags=correlation_lags(len(e),len(r))
    keep=np.abs(lags)<=max_frames
    return int(lags[keep][np.argmax(np.abs(c[keep]))])
