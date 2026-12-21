<p align="center"><img src="docs/banner.svg" width="100%" alt="ShortcutLM · Tiny transformers for Apple Shortcuts"></p>

<p align="center"><strong><a href="https://lolcaken.github.io/ShortcutLM/">Project site</a> · <a href="docs/INSTALLATION.md">Installation</a> · <a href="docs/V2.md">Architecture</a> · <a href="benchmarks/answers.tsv">Predictions</a> · <a href="LICENSE">MIT</a></strong></p>

# ShortcutLM

Run compact neural language models offline through Apple Shortcuts actions. Training uses a computer. Your iPhone generates replies locally.

## 5.6 · Shared interface test preview

[**Download the signed shortcut**](https://github.com/lolcaken/ShortcutLM/releases/download/v5.6.0-preview.3/ShortcutLM56.shortcut) · [Weights and checksums](https://github.com/lolcaken/ShortcutLM/releases/tag/v5.6.0-preview.3) · [Setup](docs/V56.md) · [Research](docs/V56_RESEARCH.md) · [Open gates](docs/V56_ISSUES.md)

**Updating from preview 2?** Replace ShortcutLM56 and check for **5.6 p3**. Keep your installed weights. You can read replies before saving. If a save cannot be verified, you can continue chatting with the current settings. [Save warnings and recovery](docs/V56.md#save-warnings)

Choose **New Chat** to try Nano Compact. For Micro or Experimental choose **Model Manager → Switch Model** first. Choose **Download weights** or **Manual** once. Enter `/menu` after a reply for copy, regeneration and navigation. Chat auto-save uses the Shortcuts folder, which may sync to iCloud. Select **Settings → Storage → Session only** before chatting to opt out.

One workflow supports six students trained with local SmolLM2-135M signals. Open **System Status → Refresh Status** to inspect the model, battery and timing when available. The [macOS payload comparison](https://github.com/lolcaken/ShortcutLM/actions/runs/50909058179) and Python menu tests passed. **iPhone testing is pending. Keep 5.1.** All six students improved on the small paraphrase set and regressed on the historical suite. Unfamiliar questions can produce nonsense.

[Build and resume](PROGRESS.md) · [Training attribution](v56/NOTICE) · [Website screenshots](docs/V56.md#website-screenshots)

## 5.1 · Offline release candidates

**[Get Nano, Micro or Experimental](https://lolcaken.github.io/ShortcutLM/#downloads)** · [Signed files and checksums](https://github.com/lolcaken/ShortcutLM/releases/tag/v5.1.0-family.7)

Install one shortcut. Choose **Download weights** for CDN setup or **Manual • Choose file** for the matching .weights.txt from the release. Allow notifications and folder access. Keep its weights downloaded for offline use. Physical verification of this refresh is pending.

**[Start with Diagnostics](https://github.com/lolcaken/ShortcutLM/releases/download/v5.1.0-rc.1/ShortcutLM-Diagnostics.shortcut)** · [Test file](https://github.com/lolcaken/ShortcutLM/releases/download/v5.1.0-rc.1/probe.json) · [Original 5.1 builds](https://github.com/lolcaken/ShortcutLM/releases/tag/v5.1.0-rc.1) · [Install and reproduce](docs/V51.md)

| Model | Learned parameters | Active maximum | Historical accuracy | Installation |
|---|---:|---:|---:|---|
| Nano | 5,107,527 | 732 | 66.0% | 16.57 MB on first run |
| Micro | 10,146,401 | 972 | 61.4% | 32.31 MB on first run |
| Experimental | 20,918,462 | 1,452 | 68.0% | 65.37 MB on first run |

The older shared engine opens the original three JSON packages. Keep the model JSON in Files → On My iPhone. Archive signatures and action lists [passed macOS checks](https://github.com/lolcaken/ShortcutLM/actions/runs/50844936979). Physical testing is pending. These models still make frequent mistakes, especially on unfamiliar wording.

## NanoV5 · Archived research preview

**Known iPhone failure** — V5 returned zero decoded coefficients during inference and diagnostics. Use the 5.1 candidate to test the replacement numeric path.

**[Download signed NanoV5](https://github.com/lolcaken/ShortcutLM/releases/download/v5.0.0-preview.1/NanoV5.shortcut)** · [Model report](docs/V5.md) · [10,624 fresh questions](benchmarks/v5-blind.tsv.gz) · [macOS verification](https://github.com/lolcaken/ShortcutLM/actions/runs/50687202871)

4,982,062 learned parameters · 100M pretraining positions · up to 585 active coefficients per decoding step.

Open **Diagnostics** and check for **−62**. In **Chat with AI**, try `my hat is red`. Select **Follow up** and ask `what color is it`. Follow up includes the previous question. **Ask again** starts fresh. **Settings** changes word limits and counts.

On templated transfer questions, the preview matched 55.1% of targets versus 35.9% for ExperimentalV4. Multiple objects and unfamiliar nouns caused major regressions. Replies are usually one word. Open-ended answers can be nonsensical. Physical iPhone testing remains pending.

## V4.1 · Chat from the start menu

Open **Chat with AI** or try **Example prompts**. Choose **Settings** to limit replies to 1, 4 or 8 words and show word counts. **Ask again** keeps the model loaded. **Chat history** lets you review and clear this session. Each question is independent.

If you saw a Math error, import the new signed copy. Choose **Diagnostics** and look for **−62** before trying `hello`.

Start with **NanoV4**. It handles slang like `yo` and `hru`, uses learned fallback inputs for missing words and generates up to eight words offline. The old “No recognized words” exit is gone. Unfamiliar inputs can still produce unrelated answers.

| Signed iPhone download | Parameters | Estimated hello reply actions | New challenge |
| --- | ---: | ---: | ---: |
| [NanoV4](https://github.com/lolcaken/ShortcutLM/releases/download/v4.1.0/NanoV4.shortcut) | 500,385 | 569 | 941/2,000 |
| [MicroV4](https://github.com/lolcaken/ShortcutLM/releases/download/v4.1.0/MicroV4.shortcut) | 2,000,369 | 813 | 860/2,000 |
| [ExperimentalV4](https://github.com/lolcaken/ShortcutLM/releases/download/v4.1.0/ExperimentalV4.shortcut) | 10,000,585 | 1,179 | 1,040/2,000 |

Action estimates come from a local plist harness. V4.1 has not been tested on a physical iPhone. The smaller Fast models remain available below. MicroFast and ExperimentalFast scored higher than their V4 counterparts on the new challenge.

[Build and evaluation report](docs/V4.md) · [Signed release](https://github.com/lolcaken/ShortcutLM/releases/tag/v4.1.0) · [Verified archives](https://github.com/lolcaken/ShortcutLM/actions/runs/50685856089)

Settings offers reply length and word counts. Ask again skips the main menu. Chat history lasts until Done or the session limit of 100 menu iterations. The model processes each prompt independently. If Diagnostics fails, record the device language, iOS version and failing action without sharing private messages.

## Fast edition

Download the signed file, open it from Files, review the actions and try `hello`. Fast asks one question, uses greedy decoding and generates up to five words.

| Signed workflow | Complete hello reply, V2 → Fast actions | Fresh prompts |
| --- | ---: | ---: |
| [NanoFast](https://raw.githubusercontent.com/lolcaken/ShortcutLM/e55fdaf61c247f35e15bb457cd376f9040b04677/shortcuts/release/NanoFast.shortcut) | 5,655 → 267 | 31/48 |
| [MicroFast](https://raw.githubusercontent.com/lolcaken/ShortcutLM/e55fdaf61c247f35e15bb457cd376f9040b04677/shortcuts/release/MicroFast.shortcut) | 22,209 → 431 | 33/48 |
| [ExperimentalFast](https://raw.githubusercontent.com/lolcaken/ShortcutLM/e55fdaf61c247f35e15bb457cd376f9040b04677/shortcuts/release/ExperimentalFast.shortcut) | 40,186 → 759 | 37/48 |

These counts come from a local action harness. Physical iPhone speed and compatibility are unverified. [Benchmark results and tradeoffs](docs/FAST.md) · [Archive verification](https://github.com/lolcaken/ShortcutLM/actions/runs/50677058678)

## Transformer editions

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
bash v4/run.sh             # compile and evaluate V4
bash v2/build.sh          # evaluate and compile V2 from supplied weights
bash v2/build.sh train    # train or resume, evaluate and compile
bash scripts/build.sh     # V1 comparison and regression suite
```

Each V2 model directory includes the best FP32 state dict, JSON export, vocabulary, stage metrics and compressed deployment weights. Training state for resuming is local to .cache. Signing is separate. Use the supplied signed downloads for device trials. Only run the arithmetic test harness on trusted local builds.

[Architecture](docs/ARCHITECTURE.md) · [Workflow format](docs/SHORTCUT_FORMAT.md) · [Limitations](docs/LIMITATIONS.md)
