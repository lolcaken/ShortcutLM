<p align="center"><img src="docs/banner.svg" width="100%" alt="ShortcutLM · Tiny transformers for Apple Shortcuts"></p>

<p align="center"><strong><a href="https://lolcaken.github.io/ShortcutLM/">Project site</a> · <a href="docs/INSTALLATION.md">Installation</a> · <a href="docs/ARCHITECTURE.md">Architecture</a> · <a href="benchmarks/holdout.txt">Predictions</a> · <a href="LICENSE">MIT</a></strong></p>

# ShortcutLM

Train a decoder-only transformer from scratch and compile it into Apple Shortcuts actions. Each workflow embeds its tokenizer, weights, KV cache logic and sampling controls. Inference is designed to run offline.

> [!IMPORTANT]
> **Signed research preview.** Shortcuty signed the four downloads. Apple import, execution and iPhone speed remain unverified. See the [iPhone guide](docs/INSTALLATION.md).

## Pick a model

| Signed download | Parameters | Context | Estimated first-token actions | Exact matches |
| --- | ---: | ---: | ---: | ---: |
| [Nano](https://raw.githubusercontent.com/lolcaken/ShortcutLM/main/shortcuts/release/nano.shortcut) | 2,688 | 16 | 814 | 3/7 |
| [Micro](https://raw.githubusercontent.com/lolcaken/ShortcutLM/main/shortcuts/release/micro.shortcut) | 7,616 | 32 | 1,363 | 3/7 |
| [Experimental](https://raw.githubusercontent.com/lolcaken/ShortcutLM/main/shortcuts/release/experimental.shortcut) | 28,544 | 64 | 4,733 | 2/7 |

Action estimates use the prompt `hello` in the plist harness. The seven [held-out prompts](benchmarks/holdout.txt) reveal frequent reasoning and grammar failures. [Full results](docs/MODEL_CARD.md)

## First run

1. On iPhone, download the signed file below, open it in Files and review its actions before adding it.
2. Start with the signed version of [Diagnostic](https://raw.githubusercontent.com/lolcaken/ShortcutLM/main/shortcuts/release/Diagnostic.shortcut). The expected ID is **69** and the logit is about **9.669**.
3. Try signed **Nano** with `hello`, maximum 5, temperature 0, memory 0 and arithmetic 0. The Python harness predicts `hello there`.

## Rebuild from the repository root

Tested with Linux, Python 3.12 and PyTorch 2.16.0+cpu. Training is separate from device execution.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt --index-url https://download.pytorch.org/whl/cpu
scripts/build.sh           # use supplied JSON weights
scripts/build.sh train     # optional, replaces weights and benchmark reports
```

For compilation alone use `python compiler/generate.py` with the standard library. Run `PYTHONPATH=. python tests/check.py` for numerical checks. Only use the harness on trusted project builds. It evaluates arithmetic strings. Best checkpoints are local and omitted from distribution. Seeds and CPU threads are fixed, floating-point results can vary by build. Timings vary.

[Feasibility](docs/FEASIBILITY.md) · [Architecture](docs/ARCHITECTURE.md) · [Format](docs/SHORTCUT_FORMAT.md) · [Model results](docs/MODEL_CARD.md) · [Limitations](docs/LIMITATIONS.md)

The dataset generator is training/dataset.py. Export lives in train.py and optimization in compiler/generate.py, which is also the complete workflow source. The scripts record raw observations in benchmarks/. The build script runs locally. Signed copies are in `shortcuts/release`.
