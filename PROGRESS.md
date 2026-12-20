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
