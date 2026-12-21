0.1 — Signed and unsigned workflows, synthetic training, numerical harness, device diagnostic and CPU reports.

0.2 — Public language pretraining, staged question answering, 412 evaluation prompts, three V2 model exports and seven signed workflows. Bounded reductions address the reported Calculate input-length error. Device retesting pending.

Fast edition — Three signed recurrent workflows with binary token heads and one-prompt generation. See [speed and quality results](docs/FAST.md).

V4 — Added 500K, 2M and 10M recurrent builds, learned unknown input handling, sparse phrase rows, expanded tests and a verified signed GitHub release.

4.1 — Added session menus, settings and numeric diagnostics to the three V4 models. Converted packed weights to numbers before arithmetic. Physical retesting pending.

5.0.0-preview.1 — Trained NanoV5 from scratch on 100M public positions, evaluated two curricula, introduced Follow up and published the signed preview alongside V4.1.

5.1.0-rc.1 — Three trained models, standalone diagnostics, JSON weight packages, shared engine, 2,048 output tokens, top-two sampling and new benchmark comparisons. The numeric-array change addresses the reported zero-count failure. iPhone verification is pending.

5.1 Micro Auto — Added a separate signed candidate with a fixed GitHub download, SHA-256 verification before and after caching, optional cache repair and direct chat startup. The original manual workflow remains available.

5.1 family refresh — Nano, Micro and Experimental now fetch verified compact weights on first use, announce setup stages and share one labeled chat input. The project site opens on the product overview. Physical testing pending.

5.1 distribution refresh — First run offers jsDelivr downloads with numbered progress, manual import from Files, or cancellation. Verified cached weights still load directly.

5.1 verification update — CDN setup verifies every part, uses Combine Text, and reports the stage and computed digest if verification fails.

5.1 startup verification — The three models verify the raw CDN response and check SHA-256 on a small fixture at startup. The action interpreter covers raw byte and missing response cases.

5.1 package check repair — Header checks validate exact text before comparing a numeric match count. This avoids direct numeric conditions on dynamically typed dictionary values.

5.1 reply rendering — The family preserves generated tokens directly and reports input, decoder and output counts if a reply is empty.

## 5.6 • Research previews

- Preview 1 trained Compact and Direct students across Nano, Micro and Experimental. Published signed per-tier workflows and matching local weight packages. All six improved on the 48 new questions and regressed on the historical suite.
- Preview 2 reuses those checkpoints in a single signed app. Adds a bounded main menu, continuous chat, regeneration, copying, saved settings and history, in-process switching, verified recovery copies, Safe Mode and SLMMonitor. The project site reads the model registry and compiled menus. [Test results and limitations](docs/V56_ISSUES.md). Physical iPhone testing pending.
- Preview 3 shows replies before saving, preserves session changes when a save cannot be confirmed and uses explicit backup extensions. Added read retries, legacy backup recovery and separate diagnostics for chat, settings and weights across all six models. The model files are unchanged. [Upgrade guide](docs/V56.md#save-warnings)
