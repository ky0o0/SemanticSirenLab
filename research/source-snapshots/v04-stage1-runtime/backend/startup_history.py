"""Opt-in file experiment: artificial silence history through unchanged official predict.

Not measured pre-recording, AGC, new weights, classification confidence or Live behavior.
The final history window includes the file's 32 future samples, as official lookahead does.
"""
import time
import numpy as np

def apply_history(model,audio,seconds=0):
    if isinstance(seconds,bool) or seconds not in (0,2):raise ValueError('Experimental file startup history must be 0 or 2 seconds')
    frames=model.block_frames;blocks=round(seconds*44100/frames)
    note='Disabled; standard cold reset' if not blocks else 'Artificial digital-silence history; not recorded prehistory. File-only experiment; background leakage may increase. Final window includes actual 32-sample lookahead.'
    if not blocks:return dict(startup_history_requested_seconds=seconds,startup_history_frames=0,startup_history_seconds=0,startup_history_compute_ms=0,startup_history_note=note)
    if audio.ndim!=2 or audio.shape[1]!=2 or not len(audio) or not np.isfinite(audio).all():raise ValueError('Expected finite nonempty stereo input')
    window=np.zeros((frames+64,2),np.float32);start=time.perf_counter()
    for index in range(blocks):
        if index==blocks-1:window[-32:]=np.pad(audio[:32],((0,max(0,32-len(audio))),(0,0)))
        model.step(window)
    return dict(startup_history_requested_seconds=seconds,startup_history_frames=blocks*frames,startup_history_seconds=blocks*frames/44100,startup_history_compute_ms=(time.perf_counter()-start)*1000,startup_history_note=note)
