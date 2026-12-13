# YAMNet transfer learning for traffic warning sounds: validation and held-out results

**Scope correction.** Holdout refers to the E130 split. Prior V1 records share 7/36 test source IDs, including 5/12 target sources and one exact file hash. These sources cannot all be called unseen across projects. This alone does not establish training on test labels. The original scores stand. [Cross-check](../research/data/remediation/results.json)

On the ten-class task, the head using YAMNet's internal embeddings matched 28 of the 36 held-out clips' published primary labels. The head using the original output scores matched 22. The prespecified primary metric, ten-class macro F1, was **0.7936** and **0.5948**, respectively, a difference of **+0.1988**. The test set contained six car horn clips and six siren clips. [Frozen test results](../research/data/heldout-primary-label-e132-r1/test-release.json)

## Models and recording splits

Both heads received features from the same original YAMNet forward pass. UrbanSound8K recordings were averaged across channels, resampled to 16 kHz and multiplied by a common gain of 0.75. One linear head used the 1,024-dimensional internal embedding and the other used the 521 original output scores. Each predicted one of ten classes for the complete clip. The reference YAMNet kept its original classes. Its car horn and siren scores were obtained by averaging channels 302 and 390, respectively, over all frames of each clip. [Training method](../research/protocols/yamnet-embedding-transfer-e131-r2.json)

The 180 training recordings came from original folds 1–6. The 36 validation recordings from folds 7–8 were used to select training epochs 4 and 3 for the embedding and score heads, respectively. A further 36 recordings from folds 9–10 were scored once after model selection and the evaluation method had been frozen. Each of the two evaluation sets included six car horn clips, six siren clips and three clips for each of the other eight classes. A match means agreement with the clip's published primary label. [Data split](../research/protocols/us8k-transfer-data-e130-r2.json) · [Held-out evaluation protocol](../research/protocols/heldout-primary-label-e132-r1.json)

## E131 r2 validation

| Metric | Embedding head | Score head |
|---|---:|---:|
| Ten-class primary-label matches | 26/36 (72.2%) | 24/36 (66.7%) |
| Macro F1 | 0.7099 | 0.6524 |
| Class-balanced cross-entropy (lower is better) | 0.8702 | 1.7374 |
| Car horn matches | 6/6 | 6/6 |
| Siren matches | 4/6 | 3/6 |

All three models were also compared by their ranking of the same validation clips. For each target, each of its six primary-label clips was paired with each of the 30 other clips. An AUC of 1 means the target clip received the higher score in all 180 comparisons in this batch. The comparisons share recordings, so the sample size remains 36. [Independent head audit](../research/verification/yamnet-embedding-transfer-e131-r2/selection-audit.json) · [Ranking comparison](../research/verification/yamnet-embedding-transfer-e131-r2/validation-target-comparison-lock.json)

| Validation ranking AUC | Original YAMNet | Embedding head | Score head |
|---|---:|---:|---:|
| Car horn | 1.0000 | 1.0000 | 0.9167 |
| Siren | 0.9667 | 0.9667 | 0.9778 |

## E132 held-out test

| Metric | Embedding head | Score head |
|---|---:|---:|
| Ten-class primary-label matches | 28/36 (77.8%) | 22/36 (61.1%) |
| Macro F1 | 0.7936 | 0.5948 |
| Class-balanced cross-entropy (lower is better) | 1.9530 | 1.5751 |
| Car horn matches | 4/6 | 2/6 |
| Siren matches | 3/6 | 2/6 |

Both heads matched 22 clips, only the embedding head matched six, only the score head matched zero, and both missed eight. Macro F1 gives each class equal weight. Cross-entropy also reflects the score assigned to the published class. Here the embedding head had higher macro F1 and the score head had lower cross-entropy. [Paired counts and confusion matrices](../research/data/heldout-primary-label-e132-r1/test-release.json)

The frozen protocol specified a descriptive score distribution for original YAMNet. Each recording first contributed its mean target score across frames. The following statistics summarize those means for the six recordings with each target as their primary label.

| Original test score | Clips | Median | Minimum | Maximum |
|---|---:|---:|---:|---:|
| Car horn channel on car horn clips | 6 | 0.0157 | 0.000446 | 0.9560 |
| Siren channel on siren clips | 6 | 0.1877 | 0.0000 | 0.3532 |

## Interpretation and evidence

A primary label describes the dominant sound in a recording. Clips assigned other primary labels may also contain a horn or siren. These findings describe offline whole-clip classification. Event-level annotations are needed for warning onset, missed events in continuous listening and false alarms per hour. The original folds and recorded source IDs were kept separate. Possible overlap between authors, recording sessions or pretraining data remains unknown. With six held-out clips per target, one recording changes the match proportion by about 16.7 percentage points.

This report uses the saved one-time test release, SHA-256 `c9476f838a72df37ec40c0541faa86ff618df74b08c41b15074f0ed900578bae`. A manifest records hashes for all 36 source predictions. The report required no additional inference or scoring. [Prediction manifest](../research/data/heldout-primary-label-e132-r1/prediction-manifest.json)

The report is complete and requires no user action. Warning latency, music recovery and the listening experience with a real microphone and headphones still require manual indoor, low-volume testing on the ThinkPad. Those checks belong to the ThinkPad engineering work.
