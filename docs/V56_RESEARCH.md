# SLMForge 5.6 • Model cards and measurements

**Research preview.** The strongest result on a new 48-prompt set was Nano Compact. Experimental Compact scored highest among the six on the historical suite. All six lost historical accuracy relative to their 5.1 counterparts. Performance on novel wording remains poor. Use only for experiments with short English prompts.

## Exact generated answers

Each column counts full greedy answers matching the reference, including word order. The same 16-token ceiling and answer comparison apply to each row. See [all outputs for the small sets, historical samples and category breakdowns](../benchmarks/56/).

| Student | Historical / 10,624 | Prior probes / 20 | New / 48 | New patterns / 34 |
|---|---:|---:|---:|---:|
| Nano 5.1 | 7,015 | 7 | 8 | 1 |
| Nano Compact | 5,452 | 8 | 23 | 6 |
| Nano Direct | 6,422 | 7 | 15 | 1 |
| Micro 5.1 | 6,523 | 8 | 14 | 4 |
| Micro Compact | 6,376 | 8 | 19 | 4 |
| Micro Direct | 6,146 | 7 | 15 | 1 |
| Experimental 5.1 | 7,223 | 9 | 16 | 1 |
| Experimental Compact | 6,735 | 10 | 19 | 1 |
| Experimental Direct | 6,610 | 9 | 18 | 0 |

The [48 prompts](../v56/holdout.txt) include six each for conversation, facts, common sense, reasoning, context, instructions, uncertainty and explanations. Nano Compact scored 4, 2, 0, 3, 3, 5, 4 and 2 respectively. Nano 5.1 scored 0, 2, 0, 0, 2, 3, 1 and 0. Experimental Compact lost two factual and two context answers relative to its predecessor. The older benchmark was visible during development. Direct training followed the discovery of the Compact regression. For a second check, [34 questions](../v56/challenge.py) were authored after all checkpoints were frozen with five new template families and explicit overlap checks. No further tuning used them. Exact match misses paraphrases and cannot establish safety, coherence or factual reliability. There was no independent human review.

Real Nano Compact examples from the 48-prompt test include “hey how has your day been” → “i am doing well” and “what is the exact date of my birthday” → “i do not know”. It also generated “linen path” for “which city is japan governed from” and “20” for “repeat green exactly”. The incorrect answers are examples of fluent token selection failing to capture meaning. Adjacent duplicate tokens stop decoding. The historical reports also count repeated two-word spans after decoding.

## Lineage and reproducibility

[Three Apache-2.0 checkpoints](../v56/teachers.json) have pinned revisions, model, configuration and tokenizer SHA-256 values. See [license](../v56/Apache-2.0.txt) and [attribution](../v56/NOTICE). Each was loaded using safetensors for a local CPU forward pass. The [24 calibration questions](../v56/calibration.txt) compare the first subtoken likelihood of four candidate words. This is a narrow ranking task with different chat formats. SmolLM2-135M scored 23 in 1.08 s, SmolLM2-360M-Instruct 21 in 2.98 s and Qwen2.5-0.5B-Instruct 18 in 4.11 s. Only the 135M teacher contributed student targets or initialization.

The teacher produced top-12 scores over 1,870 single-token word candidates on 7,608 prompts in a 171.17 s pass. After filtering and curriculum replacement, 7,562 training examples used first-word soft targets. At temperature 1.3 the weighted average of their binary codes is mixed into eleven target bits at 24%, falling to 8% for the last quarter. The stop bit and later tokens use the actual labels.

- Nano Compact starts with random weights. Micro and Experimental Compact initialize a subset of additive row channels from pooled, centered, normalized teacher embeddings projected by PCA. The 48- and 64-channel projections retain 34.26% and 38.79% of the centered normalized energy. All recurrent gates, the neighbor mix and decoder start independently. No transformer block was copied.
- Direct loads each corresponding 5.1 quantized row where a key matches, including previous-initial routing, and inherits the mix and output head. New rows start randomly. The continuation uses the same soft targets and one quarter of the Compact learning rate schedule. It uses no PCA initialization. All retained rows participated in the new objective.
- Six 1,000-step pilots measured supervised validation token codes out of 154 under teacher forcing. At width 32, random initialization without teacher signals scored 148, projection 149, distillation 151 and both 146. Both at widths 48 and 64 scored 152 and 147. These pilots isolate initialization on Nano, with no causal claim for larger models. On a fixed stride of 664 historical prompts, quantized Compact predictions agreed with their floating snapshots on 627, 641 and 643. Exact answers changed by −1, −2 and −3. See the compression fields for all six variants.

[Data sources](../v51/DATA.md) include the pinned MIT CommonsenseQA training split and the project's own curriculum. The restored source digest is checked in [prepare.py](../v56/prepare.py). Lowercased normalized deduplication and exclusion of test and validation questions produce 78,488 training inputs. There are 52,093 base, 10,348 extension, 7,861 [new lesson](../v56/lessons.txt) and generated exercises, 4,094 copy and 4,092 public QA rows. The 70 validation prompts are drawn from the extension set. Exact overlaps are filtered. Training and validation still share concepts and templates. Pretraining contamination cannot be excluded.

## Training and deployment

| Student | Width | Stored | Gradient signal | Active max | Positions processed | Seconds | Selected / scheduled steps | Validation BCE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Nano Compact | 32 | 334,764 | 213,088 | 492 | 16,395,888 | 67.9 | 14k / 14k | .001285 |
| Nano Direct | 48 | 847,644 | 468,448 | 732 | 5,864,106 | 30.1 | 5k / 5k | .001346 |
| Micro Compact | 48 | 501,276 | 304,053 | 732 | 19,918,123 | 92.8 | 17k / 17k | .000811 |
| Micro Direct | 64 | 1,212,620 | 590,569 | 972 | 5,852,650 | 41.7 | 5k / 5k | .001378 |
| Experimental Compact | 64 | 672,716 | 427,629 | 972 | 22,247,097 | 139.6 | 15k / 19k | .000962 |
| Experimental Direct | 96 | 1,893,612 | 889,862 | 1,452 | 5,858,165 | 62.3 | 5k / 5k | .000771 |

Positions include repeated input prefixes under weighted sampling. Each curriculum pass over the expanded supervised sequences would contain 1,091,950 positions. Each student used one host CPU thread and a batch of 128. Training used sparse row moments, AdamW for shared parameters, cosine decay, gradient clipping, seed 5600 + width and validation every 1,000 steps. The last 45% of Compact and all of Direct used simulated rounding with straight-through gradients during training. All six schedules finished. Validation is per-bit binary cross-entropy on the supervised targets.

Stored counts are independent coefficient slots for one student. Gradient signal counts individual row coordinates with nonzero tracked second moments at selection plus the shared head, bias and mix. It does not guarantee every update survived rounding. The 2D-wide row stores an additive value and a gate per channel. One row and at most 13D + 12 shared coefficients are used per generation step. The output vocabulary has 2,048 words. Lowercase input uses selected English suffix boundaries, digit pairs, initial-based fallback and a generic unknown row. Output cannot spell arbitrary new words. Compact skips the contextual lookup. Direct first tries a preceding-initial key. A diagonal recurrent update, learned neighbor mix, ReLU and 12 logits implement the decoder. Eleven signs choose a word and the final sign predicts completion. Top-two sampling can flip the least certain bit. [Numerical reference](../v51/predict.py) · [Native kernel](../v51/build.py) · [Runtime](../v56/app.py).

## Timing and action counts

[Isolated Python runs](../benchmarks/56/performance.json) report Linux process peak RSS, checkpoint opening, hash plus JSON opening, prompt lookup, first logits and full answer. The table uses medians across three processes with 120 warm iterations per process. The prompt was “hello”, yielding two tokens. First logits omit word rendering. Weight size covers the prepared text download. Disk use with recovery is twice that size, plus the shared shortcut and saved state.

| Model | Weight MB | Open checkpoint ms | Peak MiB | First logits µs | Warm reply µs | Additional actions |
|---|---:|---:|---:|---:|---:|---:|
| Nano 5.1 | 16.57 | 182.9 | 31.2 | 36.7 | 75.4 | 786 |
| Nano Compact | 1.13 | 30.7 | 17.5 | 27.3 | 55.3 | 789 |
| Nano Direct | 2.70 | 77.1 | 25.9 | 37.2 | 75.3 | 976 |
| Micro 5.1 | 32.31 | 347.5 | 48.5 | 45.8 | 93.1 | 962 |
| Micro Compact | 1.62 | 52.2 | 20.0 | 36.0 | 75.4 | 965 |
| Micro Direct | 3.78 | 107.7 | 30.4 | 46.9 | 94.8 | 1,152 |
| Experimental 5.1 | 65.37 | 452.3 | 82.3 | 66.5 | 138.0 | 1,362 |
| Experimental Compact | 2.13 | 53.3 | 22.0 | 47.3 | 96.0 | 1,141 |
| Experimental Direct | 5.79 | 159.2 | 40.7 | 66.1 | 134.9 | 1,552 |

The serialized-action harness counts the extra actions for a second independent question in the same session. 5.6 uses auto-save and current-message-only context for comparison. For that prompt, Nano and Micro Compact each take three more actions than 5.1. Experimental Compact saves 221. Direct has higher action counts. The preview 3 interface adds 166 actions for a second “hello” compared with the per-tier preview, including 46 more than preview 2. The [app matrix](../benchmarks/56/app.json) includes setup and additional prompts. The Python speedups of 1.36×, 1.23× and 1.44× miss the 2× goal. They do not predict iPhone latency. Native arrays are decoded lazily. Parsing two-digit packed text with regex took 10.8–33.2 µs per row on this host compared with 4.2–12.2 µs for JSON. A cached list is cheap in Python, but native caching of every decoded row would add dictionary updates. The engine caches the package and vocabulary for a session. It rereads and verifies the file on a fresh launch.

The controlled comparison covers diagonal versus context-routed recurrence, projection, distillation, quantization and storage. There is no measured comparison with full teacher layer pruning, an on-device transformer or a GRU in this release. New training and deployment must clear the [open gates](V56_ISSUES.md).
