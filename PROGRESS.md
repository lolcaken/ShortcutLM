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
