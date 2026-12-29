# ShortcutLM iPhone calibration

Start with the [device instructions](DEVICE-TESTS.md), then record results in a copy of [RESULTS.md](RESULTS.md). The [research review](RESEARCH.md) revises the Gemini proposal and explains the decision gates.

| Artifact | Purpose |
|---|---|
| [probes.html](probes.html) | Independently run scalar WASM, SIMD, WebGPU, local file loading, offline fixture inference and bounded memory tests |
| [host.scriptable.js](host.scriptable.js) | Open that HTML from Files inside Scriptable's WebView |
| [fixture-model.json](fixture-model.json) | Tiny synthetic model for validating local JSON loading and inference |
| [echo.scriptable.js](echo.scriptable.js) | Round-trip a synthetic request through a real Shortcuts action |
| [Native workflow instructions](NATIVE-WORKFLOW.md) | Build and run a native-only computation calibration directly on iPhone |
| [Unsigned workflow](ShortcutLM%20Native%20Calibration.unsigned.shortcut) and [generator](build_native.py) | Reproducible plist for the same native tests |

Copy the HTML, fixture and scripts to the iPhone before testing. The HTML has embedded WASM and no external resources. The WAT files show the two modules used to generate the embedded bytes. For the pretrained comparison, use a locally imported SmolLM2-135M-Instruct GGUF in an installed inference engine. The [device instructions](DEVICE-TESTS.md) cover this separately.

Repository evidence is anchored to `fa7dad423cdd84ac16f80b859ef34c3e6ef2283f`. Physical results are pending.
