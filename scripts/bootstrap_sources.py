"""从已校验的 wheel 提取唯一运行时类的原文件与许可；不导入 SpeechBrain。"""
import hashlib
import json
import sys
import zipfile
from pathlib import Path

root=Path(__file__).resolve().parents[1]
wheel=Path(sys.argv[1])
manifest=json.loads((root/"vendor/manifest.json").read_text())
if hashlib.sha256(wheel.read_bytes()).hexdigest()!=manifest["speechbrain_wheel_sha256"]:
    raise SystemExit("SpeechBrain wheel hash mismatch")
with zipfile.ZipFile(wheel) as z:
    directory=root/"vendor/speechbrain"; directory.mkdir(parents=True,exist_ok=True)
    (directory/"Transformer.py").write_bytes(z.read("speechbrain/lobes/models/transformer/Transformer.py"))
    for name in z.namelist():
        if "LICENSE" in name.upper():
            (directory/Path(name).name).write_bytes(z.read(name))
print("Original SpeechBrain source and license verified")
