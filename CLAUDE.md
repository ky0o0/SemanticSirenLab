# CLAUDE.md

Rules for AI assistants working on this repository. Read this first, then
`TASK_QUEUE.md` (top section) and `DEVELOPMENT_STATUS.md` for current state.
`AGENTS.md` holds the longer history; its dated notes are true as of their own date only.

## What this project is

SemanticSirenLab is a Windows desktop research prototype: the official YAMNet model
detects Siren and Car Horn from a microphone or audio file, plays an alert, and lowers
music volume. The research question is whether software can help earphone users (including
ANC users) notice traffic warning sounds.

It is an indoor research prototype. It is not a road safety guarantee.

## Two machines, separate roles

- **Desktop (RTX 5060)**: AI data acquisition, verification, and model training (E130, E131, E132).
- **ThinkPad X14**: Windows software development, real-time Live detection, model integration.

Use separate branches and working directories. Do not duplicate the other machine's work,
and do not attribute one machine's results to the other.

## Before changing anything

Acquire the development lock with the project Python:
`scripts/development_guard.py acquire --owner <unique-name>`, renew within 5 minutes,
assert before each phase, release only your own token. Never preempt another lease and
never kill unrelated processes. An expired lease does not prove the process is gone.

## Always ask the owner first

- Installing software, downloading dependencies or models, choosing save locations
- Anything irreversible, and anything touching other projects (FRC especially)
- Pushing to the public repository

## Never do

- Open the microphone, record, play sound, or change system volume without the owner present.
  Automated tests use muted, controlled file input.
- Delete or roll back source history, failed results, models, old stable packages, or experiment data
- Upload model weights, features, training checkpoints, private audio, raw recordings,
  credentials, virtual environments, or private paths. See `PUBLICATION.md` and
  `config/publication-policy.json`.
- Change system security settings, global PATH, or JAVA_HOME
- Modify a frozen protocol's hash to make a guard pass, or work around server rate limits

## Research integrity

State evidence precisely and keep failures on record:

- Model scores are not probabilities.
- Simulation is not measurement. dBFS is not dB SPL. Digital timing is not acoustic latency.
- Code passing tests is not GUI acceptance, hardware acceptance, or road safety validation.
- Acquiring audio is not independent verification; scoring is not training; training is not
  field effectiveness.
- Keep train / validation / test separated. Never tune against the test set.
- Do not invent accuracy, miss rates, or false-alarm rates without real labels.
- Report unfavourable results rather than selecting the favourable ones.

## Working style

Read the relevant files and checkpoints first instead of scanning all history. Resume from
the actual unfinished checkpoint; do not repeat completed experiments, downloads, or packaging.
Do not reset the project because the assistant or the machine changed.

## Environment

Java 17 (compile with `--release 17`, `javac` required), CPython 3.10.11 x64.
Python environments are pinned by lock files and must not be mixed:
`.venv-yamnet` (core detection), `.venv` (legacy extraction), `.venv-litert`, `.venv-efficientat`.
Rebuild from lock files; do not copy an old machine's venv.
