"""官方网络的只读推理适配层：不编辑网络、参数或 forward/predict。"""
import ast
import hashlib
import json
import math
from pathlib import Path
from collections import OrderedDict
from typing import Optional

import numpy as np
import torch
from torch import Tensor, nn
from torch.nn import functional as F

ROOT = Path(__file__).resolve().parents[1]
OFFICIAL = ROOT / "vendor" / "SemanticHearing"
RATE, BLOCK, CONTEXT = 44100, 416, 32


def execute_definitions(path, names, scope):
    """仅选择原文件 AST 中的完整类/函数节点，跳过训练/评估导入副作用。"""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    nodes = [n for n in tree.body if isinstance(n, (ast.ClassDef, ast.FunctionDef))
             and n.name in names]
    if {n.name for n in nodes} != set(names):
        raise RuntimeError(f"Official definitions changed: {path}")
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(path), "exec"), scope)


def build_net():
    manifest=json.loads((ROOT / "vendor/manifest.json").read_text(encoding="utf-8-sig"))
    for name, expected in manifest["source_sha256"].items():
        if hashlib.sha256((OFFICIAL/name).read_bytes().replace(b"\r\n",b"\n")).hexdigest()!=expected:
            raise RuntimeError(f"Official source changed: {name}")
    if hashlib.sha256((ROOT/"vendor/speechbrain/Transformer.py").read_bytes().replace(b"\r\n",b"\n")).hexdigest()!=manifest["positional_source_sha256"]:
        raise RuntimeError("Official positional encoding source changed")
    scope = dict(torch=torch, nn=nn, F=F, Tensor=Tensor, math=math,
                 OrderedDict=OrderedDict, Optional=Optional)
    execute_definitions(ROOT / "vendor/speechbrain/Transformer.py", ["PositionalEncoding"], scope)
    execute_definitions(OFFICIAL / "src/training/dcc_tf.py", [
        "mod_pad", "LayerNormPermuted", "DepthwiseSeparableConv",
        "DilatedCausalConvEncoder", "CausalTransformerDecoderLayer",
        "CausalTransformerDecoder", "MaskNet"], scope)
    execute_definitions(OFFICIAL / "src/training/dcc_tf_binaural.py", ["Net"], scope)
    config = json.loads((OFFICIAL / "experiments/dc_waveformer/config.json").read_text())
    return scope["Net"](**config["model_params"])


def labels():
    tree = ast.parse((OFFICIAL / "src/training/datasets/curated_binaural.py").read_text())
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef))
    return ast.literal_eval(next(n.value for n in cls.body if isinstance(n, ast.Assign)
                                and any(isinstance(t, ast.Name) and t.id == "labels" for t in n.targets)))

def target_names(value):
    names=value.split(',') if isinstance(value,str) else list(value)
    names=[n.strip() for n in names]
    if not names or any(not n or n not in labels() for n in names) or len(names)!=len(set(names)):
        raise ValueError('Targets must be unique official class names; bicycle_bell is not supported by 39.pt')
    return tuple(sorted(names,key=labels().index))


class Extractor:
    def __init__(self, target="siren", threads=2, block_frames=416, legacy_copy=False):
        names=target_names(target)
        if block_frames not in (416, 832, 1664):
            raise ValueError("block_frames must be 416, 832 or 1664 (whole decoder chunks)")
        if not 1 <= threads <= 12:
            raise ValueError("Invalid CPU thread count")
        self.block_frames = block_frames
        self.legacy_copy = legacy_copy
        torch.set_num_threads(threads)
        self.model = build_net().cpu().eval()
        checkpoint = OFFICIAL / "experiments/dc_waveformer/39.pt"
        manifest = ROOT / "vendor/manifest.json"
        expected = json.loads(manifest.read_text(encoding="utf-8-sig"))["checkpoint_sha256"]
        if hashlib.sha256(checkpoint.read_bytes()).hexdigest() != expected:
            raise RuntimeError("Checkpoint hash mismatch; refusing to deserialize")
        # 官方已固定来源的 pickle checkpoint；绝不加载用户提供的任意 pt 文件。
        state = torch.load(checkpoint, map_location="cpu")
        self.model.load_state_dict(state["model_state_dict"], strict=True)
        self.label = torch.zeros(1, len(labels()))
        self.targets=()
        self.set_targets(names,reset=False)
        self._input = torch.empty((1, 2, block_frames+64), dtype=torch.float32)
        self._input_view = self._input[0].numpy().T
        self.reset()

    def set_targets(self,targets,reset=True):
        names=target_names(targets)
        if names==self.targets:return
        self.label.zero_()
        for name in names:self.label[0,labels().index(name)]=1
        self.targets=names
        if reset:self.reset()

    def fork(self,targets,block_frames=None):
        """Share immutable eval weights; retain independent label/input/stream state."""
        branch=object.__new__(Extractor)
        frames=self.block_frames if block_frames is None else block_frames
        if frames not in (416,832,1664):raise ValueError('Unsupported fork block size')
        branch.block_frames=frames;branch.legacy_copy=self.legacy_copy;branch.model=self.model
        branch.label=torch.zeros_like(self.label);branch.targets=();branch.set_targets(targets,reset=False)
        branch._input=torch.empty((1,2,frames+64),dtype=torch.float32);branch._input_view=branch._input[0].numpy().T;branch.reset()
        return branch

    def reset(self):
        # 每个独立实验/Start/AI 切换重置；连续音频块之间保留全部状态。
        self.buffers = self.model.init_buffers(1, "cpu")

    @torch.inference_mode()
    def step(self, window):
        if window.shape != (self.block_frames + 2 * CONTEXT, 2) or window.dtype != np.float32 or not np.isfinite(window).all():
            raise ValueError(f"Expected finite float32 [{self.block_frames+64},2] input window")
        if self.legacy_copy:
            x = torch.from_numpy(np.ascontiguousarray(window.T)).unsqueeze(0)
        else:
            np.copyto(self._input_view, window)
            x = self._input
        y, *buffers = self.model.predict(x, self.label, *self.buffers)
        self.buffers = tuple(buffers)
        out = y[0].T.contiguous().numpy().copy() if self.legacy_copy else y[0].T.numpy()
        if out.shape != (self.block_frames, 2) or not np.isfinite(out).all():
            raise RuntimeError("Invalid model output")
        return out

    def audio(self, audio):
        n = len(audio)
        if not n:
            raise ValueError("Audio is empty")
        block = self.block_frames
        padded = np.pad(audio, ((CONTEXT, (-n) % block + CONTEXT), (0, 0)))
        self.reset()
        return np.concatenate([self.step(padded[s:s+block+2*CONTEXT])
                               for s in range(0, n, block)])[:n]

class ExtractionBank:
    """One weight load, joint multi-hot or separate conditional states. No bell separation."""
    def __init__(self,targets='siren',strategy='joint',threads=2,block_frames=832,base=None):
        if strategy not in ('joint','independent'):raise ValueError('Unknown extraction strategy')
        self.strategy=strategy;self.block_frames=block_frames
        self.base=Extractor(targets,threads,block_frames) if base is None else base.fork(targets,block_frames);self.branches={};self.stems={}
        self._mix=np.zeros((block_frames,2),np.float32);self.set_targets(targets)
    def set_targets(self,targets):
        self.targets=target_names(targets);self.base.set_targets(self.targets)
        if self.strategy=='independent':
            for name in self.targets:
                if name not in self.branches:self.branches[name]=self.base.fork(name)
        self.reset()
    def reset(self):
        self.base.reset()
        for branch in self.branches.values():branch.reset()
        self.stems={}
    def step(self,window):
        if self.strategy=='joint':
            self.stems={};return self.base.step(window)
        self._mix.fill(0);self.stems={}
        for name in self.targets:
            output=self.branches[name].step(window);self.stems[name]=output
            np.add(self._mix,output,out=self._mix)
        return self._mix
