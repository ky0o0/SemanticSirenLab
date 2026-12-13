# SemanticSirenLab

A Windows desktop research prototype. It uses the official YAMNet model to detect Siren and Car Horn sounds, plays an alert, and automatically lowers the music volume. The research question: when someone wears earphones (including ANC), how can software help them notice warning sounds in traffic?

**For controlled indoor research only. It is not a road safety guarantee and does not replace the user's own attention.**

## Current evidence and software changes

[Replicable checks and experimental instructions](docs/REMEDIATION_ZH.md) · [numeric results](research/data/remediation/results.json)

This revision separates siren and horn confirmation and cooldown. Muted cues leave capture running. Audible cues still create an echo mask and a fresh context gap. The last user settings may differ from factory defaults. Run `python scripts/evidence_audit.py --check` to reproduce the retrospective results. The historical holdout is isolated within E130, with known prior source overlap across projects. The review includes 26 decisive recordings and three uncertain recordings. There is no continuous false-alarm rate or measured benefit to listeners.

For the Japanese form, run `python scripts/survey_denominators.py responses.csv` locally. The tool reports question-specific denominators, skip patterns and multiple-choice counts. Keep response files outside this repository. Run `python tests/test_survey_denominators.py` on synthetic fixtures.

## Earlier status (2026-12-01 snapshot)

- Version: 0.9.1-development + D132. Compatible with Java 17. Runs on CPU; no GPU needed.
- Default model: official YAMNet. Thresholds: Siren 0.20, Car Horn 0.20, both adjustable. Model scores are not probabilities.
- Pages: Live (default), Simulation, Test, Experiment, Results.
- Most evidence so far comes from digital tests and file-based simulation. Real microphones, earphones, Bluetooth, in-ear sound pressure, and human listening results have not been verified. No accuracy, miss-rate, or false-alarm claims are made.
- For detailed progress, see [DEVELOPMENT_STATUS.md](DEVELOPMENT_STATUS.md) and [TASK_QUEUE.md](TASK_QUEUE.md).

## Usage

- Start: run `StartDetection.cmd`. It opens Live by default. Starting the app does not turn on the microphone or play any sound; the microphone must be started manually.
- First-time setup: see [MIGRATION.md](MIGRATION.md). Setup scripts may download dependencies and models, so read them before running.
- The default music is not distributed in this repository. The app looks for it by file name in the current user's Downloads or Music folder, and you can also import a file by hand.
- More details (Chinese): [docs/CURRENT_USAGE_ZH.md](docs/CURRENT_USAGE_ZH.md).

## Documents

Most project documents are written in Chinese; some have Japanese versions.

- Results and scope: [RESULTS.md](RESULTS.md), [BENCHMARK.md](BENCHMARK.md), [RESEARCH.md](RESEARCH.md)
- Data and licenses: [DATASET.md](DATASET.md), [PUBLICATION.md](PUBLICATION.md), [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)
- Latest fix notes: [docs/MODEL_RECOVERY_D132_ZH.md](docs/MODEL_RECOVERY_D132_ZH.md)
- Learning material: [docs/DETECTION_CODE_GUIDE_ZH.md](docs/DETECTION_CODE_GUIDE_ZH.md), [docs/LEARNING_HEARING_ZH.md](docs/LEARNING_HEARING_ZH.md)
- Previous README versions: see the Git history of `README.md`, and [docs/README_HISTORY_THROUGH_V073.md](docs/README_HISTORY_THROUGH_V073.md) (Chinese)

## What is published

The repository contains source code, scripts, non-sensitive numeric results, and write-ups. Original audio, default music, model weights, training checkpoints, and private paths are not uploaded. Third-party sources have their own licenses, so no single license applies to everything. See [PUBLICATION.md](PUBLICATION.md).
