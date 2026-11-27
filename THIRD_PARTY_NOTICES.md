# 第三方来源和许可保留

- Semantic Hearing：Bandhav Veluri, Malek Itani, Justin Chan, Takuya Yoshioka, Shyamnath Gollakota，UIST2023。官方代码MIT，Copyright(c)2022 Bandhav Veluri。原版LICENSE保留在`vendor/SemanticHearing/LICENSE`，另在`vendor/licenses/SemanticHearing-MIT.txt`备份。原代码只读，不修改权重；checkpoint来源及许可边界见docs/TECHNICAL_SOURCES.md。
- SpeechBrain0.5.14：原版Transformer.py包含PositionalEncoding。MIT原文保留在`vendor/speechbrain/LICENSE`。本项目仅执行未经改动的这个类，不安装或运行完整训练系统。
- PyTorch1.13.1+cpu及其二进制依赖、NumPy1.24.4、SciPy1.10.1、SoundFile0.12.1及libsndfile、psutil5.9.8、typing_extensions4.12.2、cffi2.0.0、pycparser2.22：分发原许可保留在`.venv/Lib/site-packages`对应distribution和库目录，实际版本见requirements-lock.txt；未重新授权这些库。
- CPython3.10.11：Python Software Foundation，官方NuGet包，签名验证为Python Software Foundation。原许可保留在`.runtime/python310/tools`。
- 音频素材：MrAuralization、radiopassiveboy、cognito perceptu、ESC-50整理作者Karol J. Piczak，详情与使用条件见samples/SOURCES.md和ESC50-LICENSE.txt。样本与派生音频不适用本项目代码许可推定。
- Java运行时复用本机Temurin17.0.16；项目不复制或重新发布该JDK，不修改WPILib。

本项目新增部分是桌面软件和实验基础设施，不声称原创Semantic Hearing网络、训练方法或模型的已有研究成果。
