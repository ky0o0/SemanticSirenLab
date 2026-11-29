"""Explicit shape-preserving range adaptation for official classifier inputs."""
import numpy as np
def classifier_range(audio):
    if not len(audio) or not np.isfinite(audio).all():raise ValueError('Empty/nonfinite classifier audio')
    peak=float(np.max(np.abs(audio)));scale=min(1.0,.999/peak) if peak>1 else 1.0
    return (audio*scale if scale<1 else audio),scale
