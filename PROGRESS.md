# 5.6 • Shared interface test preview

[Install](docs/V56.md) · [Verification register](docs/V56_ISSUES.md) · [Model cards and benchmarks](docs/V56_RESEARCH.md) · [Signed build checks](https://github.com/lolcaken/ShortcutLM/actions/runs/50909058179)

Preview 3 fixes shared chat and settings saves. The test harness reproduced the preview 2 failure with a provider that appends a text extension to the backup. The new matrix covers that provider, failed primary and backup reads, token count preferences and cancellation. [Migration and failure handling](docs/V56.md#save-warnings)

All six schedules finished. The 135M teacher produced 7,608 score distributions. The Compact students processed 16,395,888 / 19,918,123 / 22,247,097 supervised input positions with repeats. The Direct runs added 5,864,106 / 5,852,650 / 5,858,165 positions. Validation selected steps 14k / 17k / 15k for Compact and 5k for each Direct checkpoint. No extra training ran during the UI revision. Logs and full training histories are in benchmarks/56. Model folders contain the quantized best checkpoints split into numbered gzip parts. Local optimizer snapshots in .cache/56 stay outside Git.

The per-tier signed archive check and the shared macOS job passed. All 117 shared menu choices were exercised in 561 Python harness sessions. All 11 shared files, 13 first-preview files and six CDN responses matched local bytes. The new students improved on 48 prompts, lost historical accuracy and generalized poorly on 34 new probes. A 2× warm speedup was not reached. Physical iPhone test and timing evidence are outstanding.

## Build without training

Run in a clean checkout with Python 3.12. The property-list generator, weight packer and action tests need only the standard library. The existing signature belongs to this exact workflow. Changed actions need fresh signatures.

```sh
python -m v51.family
python -m v56.release
python -m v56.app_release
python -m v56.test
python -m v56.test_app
python scripts/verify.py
python -m v56.check_downloads --shared --release
python -m v56.registry
python site51/render.py
```

The signed app and its release files appear under .cache/56/shared. Full signature and action comparison needs macOS with aea and aa. Linux verifies the certificate chain only. For the site tests, install Python Playwright and Chromium at /usr/bin/chromium. Run `python -m http.server 8018 -d docs` and separately `python site51/test.py`. The legacy file-picker test requires `python -m v51.release` first.

## Training and resume

Use the environment recorded in v56/requirements.txt with a CPU build of torch and curl. Install the root training dependencies too. For a fresh reproduction run `bash v56/run.sh`. Set SLM_TEACHERS to a persistent directory for teacher files. Use an empty .cache/56 for independent changes to the teacher, preprocessing or schedules. The script reuses existing artifacts, resumes every 1,000 optimizer steps and reuses teacher batches. For a continuation with prepared tensors and optimizer state, run the appropriate line below.

```sh
python -m v56.forge Nano distill
python -m v56.forge Micro
python -m v56.forge Experimental
python -m v56.forge Nano direct
python -m v56.forge Micro direct
python -m v56.forge Experimental direct
python -m v56.evaluate Nano Micro Experimental NanoDirect MicroDirect ExperimentalDirect
python -m v56.challenge
python -m v56.performance
```

Reproduction can vary across CPU and library versions. Do not reuse a published CDN tag or release checksum for a changed checkpoint. The immutable manifest fails closed on a mismatch.

---

# 5.1 candidate · primary schedules finished

[Release](https://github.com/lolcaken/ShortcutLM/releases/tag/v5.1.0-rc.1) · [Reproduction and resume commands](docs/V51.md) · [Logs](benchmarks/51)

Nano reuses 100M public positions. Micro and Experimental each completed 200M. Supervised positions were 20,110,557 / 24,844,655 / 28,388,537. Selected steps were 13,000 / 16,000 / 19,000. Re-run `python -m v51.train Nano`, `python -m v51.train Micro` or `python -m v51.train Experimental` with the corresponding .cache/51 directory to restore optimizer state. No more scheduled steps remain.

The signed release passed archive verification. Physical import, numeric decoding, large-file memory use and timings need device tests. New wording and open-ended generation remain weak. The larger research runs have no checkpoints. The model manager uses the Files picker for selection and Files for removal. Transcript persistence is manual.

---

# ShortcutLM • NanoV5 preview

- Completed 100,000,000 public next-word positions, a 24,000-step first curriculum (36,073,740 prefix positions) and a separate 30,000-step extended curriculum (48,280,242). Both transfer from the same foundation. The deployed extended checkpoint is step 29,500.
- 4,982,062 learned scalar slots. Held-out transfer scored 5,850/10,624 versus 3,818/10,624 for ExperimentalV4. See [the report](docs/V5.md) for regressions. The two supervised runs share pretraining. No current training steps remain.
- Rebuild from exports with `bash v5/run.sh`. Install training dependencies with `python -m pip install -r v5/requirements.txt`. Train or resume with `bash v5/run.sh train`. Then run `python -m v5.benchmark` and `python -m v5.scale`. The local resume files are .cache/v5/foundation, .cache/v5/foundation.mask and .cache/v5/NanoV5-extended.pt. The archive in the shared workspace includes these files and the vocabulary. Extract into the repo root. Public data caches can be regenerated. The stream digest must match before resuming.
- Release v5.0.0-preview.1 passed macOS archive checks. Physical iPhone testing remains pending. Run Diagnostics, then test hello and Follow up. Long replies, broad open questions, two-object binding and novel concepts are unresolved. Micro through Titan remain research targets. No larger checkpoint has been trained. The 25 MB signing limit blocks the current single-file format above Nano.

# ShortcutLM V2 progress

All five training stages and stage 6 deployment experiments ran on CPU. Seeds, schedules and source hashes are in v2/. No further epochs are pending for these builds.

| Build | Processed positions | Best reply step | Best checkpoint |
|---|---:|---:|---|
| Nano V2 | 4,505,278 | 384 | models/nano2/weights.pth |
| Micro V2 | 5,206,291 | 440 | models/micro2/weights.pth |
| Experimental V2 | 9,625,480 | 800 | models/experimental2/weights.pth |

See the per-stage report.json files. Experimental stopped stages 3 and 4 early on validation plateaus. Counts include context and repeat passes. They exclude pilots and separate INT4 tuning. Validation selected per-row INT8 for all deployments. A 271K pilot stopped after the planned comparison because scalar execution cost was high.

From the repository root use `PYTHONPATH=. python v2/train.py nano2 micro2 experimental2` to resume from local .cache state, or train from seed without that cache. Keep the whole cache together for exact continuation, including per-stage best files. `bash v2/build.sh` evaluates and compiles exported models. `bash v2/build.sh train` includes training. Signing is separate. For pilots use `PYTHONPATH=. python v2/train.py pilot`, then `PYTHONPATH=. python v2/ablate.py` and `PYTHONPATH=. python v2/qat.py`.

Remaining work is physical iPhone validation. A prior Experimental build hit Calculate “Input too long”. All seven rebuilt workflows split large expressions. Verify Diagnostic, Nano V2 and the Experimental replacement on iOS before assuming compatibility. Device timing, memory and numeric precision remain unknown.

## Fast edition

Trained three separate recurrent models on 15,207 examples, compiled and signed them, and checked the 48-prompt set against each workflow. See [Fast](docs/FAST.md) for reproduction. On-device measurements are pending.

## V4 · Signed release

All three builds completed public pretraining, supervised tuning, quantization, single-word calibration and 1,700 additional refinement steps. Each used 5,791,720 public positions. Initial QA positions were 11,575,308 / 13,092,166 / 15,252,730. Selected main steps were 8,500 / 9,500 / 12,000. Selected refinement steps were 1,400 / 1,100 / 1,200. Exported checkpoints are in models/*V4. The signed downloads passed macOS verification. See [results](docs/V4.md). Resume with matching cache via `bash v4/run.sh train`, or use `bash v4/run.sh` to compile and evaluate the released weights. Remaining priorities are iPhone validation and improving generalization. Ultra and Titan remain research targets.
