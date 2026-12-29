# Revised hybrid architecture and independent claim audit

## Decision

Evaluate a separate Shortcuts-driven candidate using off-the-shelf iPhone capabilities and existing inference engines. Development and artifact preparation run on Windows. Inference, model assets and execution dependencies must work with cellular and Wi-Fi off after setup. Keep Shortcuts as the primary interface and retain current 5.1, 5.6, P4 and Linked artifacts and implementations. Swift, Xcode, custom native apps and new App Intents are outside the requirements.

| Candidate | What to establish |
|---|---|
| Shortcuts → Scriptable action → local execution | Independently measure input/output transport and local WebView capability. Establish whether the same host can run an unchanged engine, return its result, and restart offline. The interactive WebView and separate echo do not establish that combined path. |
| Shortcuts → Safari/Home Screen web app | Explore a foreground handoff only. Test cached code, local model access and an actual return to the originating flow. A URL launch alone provides no synchronous response contract. |
| Shortcuts → an installed inference app | Use documented actions on the actual installed version if available. A manual offline model run is an engine control. Keep it separate from a verified Shortcuts integration. |
| Shortcuts native actions | Establish a physical baseline using the independent native calibration. Existing releases remain separate usable implementations. |

A small GGUF on an existing engine is the first pretrained test. wllama is a candidate when its selected version, worker/WASM assets, origin, local files and app handoff can all be verified. WebGPU compute success only qualifies the browser primitive. It does not qualify WebLLM, wllama or a particular model. Leave the backend decision open.

## Findings from the Gemini report

| Claim | Independent disposition |
|---|---|
| Custom Swift llama.cpp App Intents is the primary recommendation | Ineligible. The same applies to a custom MLX, Core ML, ExecuTorch or Foundation Models wrapper, App Groups and Xcode-dependent measurements. A system or installed-app action would need separate verification. |
| All iOS browsers are WebKit | Too broad. Apple has regional alternative-engine entitlements. Record the actual browser, engine and OS build. [Apple developer documentation](https://developer.apple.com/support/alternative-browser-engines-jp/) |
| Safari WebGPU plus a fixed binding threshold proves model viability | WebKit documents WebGPU in Safari 26. Compute also requires a compatible host context, device, pipeline and readback. Adapter/device API limits differ from available process memory. [WebKit release notes](https://webkit.org/blog/17333/webkit-features-in-safari-26-0/) · [WebGPU specification](https://www.w3.org/TR/webgpu/) |
| WASM availability implies SIMD and threading | Separate features. Execute an exported scalar operation and an exported vector operation. Cross-origin isolation and SharedArrayBuffer are prerequisites for typical web threads, and their presence alone cannot prove a worker or shared-memory execution path. Emscripten #25905 reports a shared-memory workload on 26.2. Its scope does not establish universal scalar/SIMD failure. [Emscripten issue](https://github.com/emscripten-core/emscripten/issues/25905) |
| A universal 400 MB WebKit memory ceiling, 1 GB storage quota and 6 GB native cap | No universal budget follows from those observations. Disk quota, touched linear memory, process footprint and GPU memory are different measures. WebKit documents percentage quotas and eviction rules, with a distinct first-party Home Screen ITP exemption. Its quota policy gives no model residency guarantee. [Storage policy](https://webkit.org/blog/14403/updates-to-storage-policy/) · [Tracking prevention](https://webkit.org/tracking-prevention/) |
| Scriptable callbacks and Apple's JavaScript action provide a generic background inference bridge | Scriptable documents WebView and shortcut input/output. Their combined inference behavior must be measured. Apple's JavaScript action requires a page supplied from the share sheet and has an execution time limit. No reported 25/55-second intent limits belong in this design. [Scriptable WebView](https://scriptable.app/docs/reference/webview/) · [Apple JavaScript action](https://support.apple.com/en-euro/guide/shortcuts/apd218e2187d/ios) |
| Adjacent-phone runtimes and A18 hardware estimates are commitments | Nearform's runs describe specific runtimes, models, devices and conditions. A report of a tab reload, success, or slowdown is evidence for that configuration. Transfer to a different phone, OS build or host remains open. The quoted bandwidth, per-process cap and thermal figures are planning assumptions. [Nearform experiments](https://nearform.com/insights/web-ai-runtimes-five-ways-to-run-a-language-model-in-the-browser/) |
| 5.6 and P4 have fixed words and cannot spell arbitrary words | 5.6 uses 2,048 word IDs. P4 uses 1,627 output IDs including pieces, source copying and memory references. These channels can surface names outside a fixed word list. Their correctness remains limited. Evidence is in `v51/predict.py`, `p4/inference.py` and the P4 reserve. |
| The 789–1,552 action counts also need the shared shell surcharge | Those counts already come from `benchmarks/56/app.json` for shared preview 3. For Nano Compact, the per-tier 623 rises to 789. Adding 166 again double-counts the overhead. The inspected values are simulated. |
| NanoV5 and preview 2 incidents prove exact native root causes | NanoV5 reported zero decoded coefficients and the original numeric conversion was simulated. The backup-extension failure reproduces preview 2 symptoms in a fixture. The exact on-device paths remain unresolved. See `docs/V51.md` and `docs/V56_ISSUES.md`. |

### Arithmetic corrections

The decision scores 4.61, 2.42, 4.18, 4.47 and 4.14 reproduce the published weighted matrix. They are subjective and rank disallowed architectures, so they do not select a compliant backend.

For the bandwidth model, if the assumed rate is 60 decimal GB/s and the file sizes are **decimal MB**, rate divided by bytes touched per token gives the following conditional upper estimates. File size is only a proxy for touched bytes. Real decode depends on the engine, precision, prompt, cache, memory traffic and thermal state.

| Assumed weight MB | Ideal tokens/s | At an assumed 35% / 55% / 75% |
|---:|---:|---|
| 101 | 594.1 | 207.9 / 326.7 / 445.5 |
| 256 | 234.4 | 82.0 / 128.9 / 175.8 |
| 397 | 151.1 | 52.9 / 83.1 / 113.4 |
| 469 | 127.9 | 44.8 / 70.4 / 95.9 |
| 758 | 79.2 | 27.7 / 43.5 / 59.4 |
| 1,000 | 60.0 | 21.0 / 33.0 / 45.0 |
| 1,900 | 31.6 | 11.1 / 17.4 / 23.7 |

For the artifact separately labeled **758 MiB**, use 794,820,608 bytes, giving 75.5 ideal tokens/s under the same assumption. The published table effectively multiplied by 1,024 when converting decimal MB to GB. No row guarantees a comfortable decode rate.

The simple FP16 KV formula is layers × KV heads × head dimension × 2 arrays × 2 bytes. For Qwen2.5-0.5B-Instruct, 24 × 2 × 64 × 4 = 12 KiB/token, or 48 MiB at 4,096 tokens. For Qwen3-0.6B, 28 × 8 × 128 × 4 = 112 KiB/token, or 448 MiB at 4,096. These are raw full-cache payloads. Sliding-window/hybrid caches, model padding and quantized block overhead must be modeled per engine. A Q8_0 ratio of 34/64 applies to complete value blocks and is insufficient to predict runtime RSS. [Qwen2.5 config](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct/blob/main/config.json) · [Qwen3 config](https://huggingface.co/Qwen/Qwen3-0.6B/blob/main/config.json) · [ggml data structures](https://github.com/ggml-org/llama.cpp/blob/master/ggml/src/ggml-common.h)

The budget table labels MiB-derived KV numbers MB, treats file bytes as resident bytes and assumes unmeasured runtime and WebKit overheads. For example, the listed Gemma WASM components sum to 615.4 in the table's mixed units and add to 871.4 with the duplicate. That arithmetic is consistent under the table's assumptions. It remains an estimate, as does assuming the native mmap row has identical peak and steady footprints. Keep byte units explicit and record actual file size, measured stage and the available memory proxy independently.

## Milestones without circular dependencies

1. **Package runnable probes.** The setup, echo and native action workflow can run independently. Complete on Windows without any trained model or app integration.
2. **Collect physical calibration.** Run browser primitives, Scriptable echo, native compute and the offline cold-relaunch test in any order once their own setup is complete. Record host-specific failures. No Xcode, model integration or timing threshold is prerequisite.
3. **Measure an existing pretrained engine.** Manually import one small GGUF and measure a fresh offline run. This can happen alongside step 2. Streaming UI and warm model reuse are separate observations.
4. **Review results.** A later authorized integration experiment would require a host that passes a cold offline run, a compatible engine and measurable two-way Shortcuts transport. Define an actual whole-turn test at that point. Evaluate quality, sustained runs, fallback and release afterward.

This delivery stops at step 1. The Gemini M1 gate required the functional native model and App Intent developed in its own M2 and M3. Its persistence test also assumed later session support. Neither is a prerequisite to calibrate this delivery.
