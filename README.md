<p align="center"><img src="docs/banner.svg" width="100%" alt="ShortcutLM · Tiny transformers for Apple Shortcuts"></p>

<p align="center"><strong><a href="https://lolcaken.github.io/ShortcutLM/">Project site</a> · <a href="docs/INSTALLATION.md">Installation</a> · <a href="docs/V2.md">Architecture</a> · <a href="benchmarks/answers.tsv">Predictions</a> · <a href="LICENSE">MIT</a></strong></p>

# ShortcutLM

Train a decoder-only transformer from scratch and compile it into Apple Shortcuts actions. Each workflow embeds its tokenizer, weights, KV cache logic and sampling controls. Inference is designed to run offline.

> [!IMPORTANT]
> **V2 signed builds.** If a previous workflow stopped with “Input too long”, download a fresh copy below. Every rebuild splits large Calculate expressions. Physical device testing is still pending.

## Choose a model

| Signed download | Parameters | Context | First-token steps | V1 → V2 / 352 | Transfer / 60 |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Nano V2](https://raw.githubusercontent.com/lolcaken/ShortcutLM/85f8873867a88d91c2b3e52c46b478763706afe3/shortcuts/release/nano2.shortcut) | 14,208 | 24 | 2,230 | 8 → 216 | 9 |
| [Micro V2](https://raw.githubusercontent.com/lolcaken/ShortcutLM/85f8873867a88d91c2b3e52c46b478763706afe3/shortcuts/release/micro2.shortcut) | 46,336 | 40 | 10,579 | 17 → 328 | 21 |
| [Experimental V2](https://raw.githubusercontent.com/lolcaken/ShortcutLM/85f8873867a88d91c2b3e52c46b478763706afe3/shortcuts/release/experimental2.shortcut) | 107,520 | 64 | 19,666 | 51 → 348 | 19 |

Start with **Nano V2** for cost or **Micro V2** for unfamiliar prompts. Steps are estimates from the offline plist harness on `hello`. Answers are greedy exact matches without symbolic help. The 352 prompts share patterns with training. The [60 transfer prompts](benchmarks/transfer.tsv) expose substantial generalization failures.

**Lighter signed rebuilds** · [Nano V1](https://raw.githubusercontent.com/lolcaken/ShortcutLM/85f8873867a88d91c2b3e52c46b478763706afe3/shortcuts/release/nano.shortcut) · [Micro V1](https://raw.githubusercontent.com/lolcaken/ShortcutLM/85f8873867a88d91c2b3e52c46b478763706afe3/shortcuts/release/micro.shortcut) · [Experimental V1](https://raw.githubusercontent.com/lolcaken/ShortcutLM/85f8873867a88d91c2b3e52c46b478763706afe3/shortcuts/release/experimental.shortcut) · [Original release snapshot](https://github.com/lolcaken/ShortcutLM/tree/661e42ec61cd9210444557059e1fb662a5a35eca)

[Training report](docs/V2.md) · [Dataset manifest](v2/DATA.md) · [Progress and checkpoints](PROGRESS.md) · [iPhone guide](docs/INSTALLATION.md)

## First run

1. On iPhone, download the signed file below, open it in Files and review its actions before adding it.
2. Start with the signed version of [Diagnostic](https://raw.githubusercontent.com/lolcaken/ShortcutLM/85f8873867a88d91c2b3e52c46b478763706afe3/shortcuts/release/Diagnostic.shortcut). The expected ID is **69** and the logit is about **9.669**.
3. Try signed **Nano V2** with `hello`, maximum 5, temperature 0, memory 0 and arithmetic 0. The Python harness predicts `hello there`.

## Rebuild from the repository root

Tested with Linux, Python 3.12 and PyTorch 2.16.0+cpu. Training is separate from device execution.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt --index-url https://download.pytorch.org/whl/cpu
bash v2/build.sh          # evaluate and compile V2 from supplied weights
bash v2/build.sh train    # train or resume, evaluate and compile
bash scripts/build.sh     # V1 comparison and regression suite
```

Each V2 model directory includes the best FP32 state dict, JSON export, vocabulary, stage metrics and compressed deployment weights. Training state for resuming is local to .cache. Signing is separate. Use the supplied signed downloads for device trials. Only run the arithmetic test harness on trusted local builds.

[Architecture](docs/ARCHITECTURE.md) · [Workflow format](docs/SHORTCUT_FORMAT.md) · [Limitations](docs/LIMITATIONS.md)
