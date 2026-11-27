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


class Extractor:
    def __init__(self, target="siren", threads=2, block_frames=416, legacy_copy=False):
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
        self.label[0, labels().index(target)] = 1
        self._input = torch.empty((1, 2, block_frames+64), dtype=torch.float32)
        self._input_view = self._input[0].numpy().T
        self.reset()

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
