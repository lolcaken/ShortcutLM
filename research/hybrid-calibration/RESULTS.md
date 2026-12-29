# Calibration results

## Verified on Windows

- Embedded scalar and SIMD modules instantiated under Node and returned 42 and 44.
- The offline fixture and selected local JSON fixture produced scores `[5,-1]`. An in-memory test file exercised GGUF header parsing. No pretrained weights were needed for these checks.
- The synthetic 32 MiB WASM grow-and-touch run completed under Node. This is a host check of the probe logic.
- The Scriptable echo logic returned a Unicode payload and rejected malformed JSON with mocked Scriptable APIs.
- The repository Python action interpreter produced the nine expected native results with injected dates. The simulated loop is not an iPhone timing result.

## Physical device record

| Probe | Device and host | Conditions | Result | Timing or last successful step | Evidence or exact error |
|---|---|---|---|---|---|
| WASM scalar | | | Pending | | |
| WASM SIMD | | | Pending | | |
| WebGPU dispatch/readback | | | Pending | | |
| Local model fixture and optional GGUF header | | | Pending | | |
| Bounded memory | | | Pending | | |
| Bundled offline cold relaunch | | | Pending | | |
| Shortcuts round trip | | | Pending | | |
| Existing engine with local pretrained GGUF | | | Pending | | |
| Native-only timing | | | Pending | | |

For native runs include the CSV rows or manual timings, repeat count and expected arithmetic result. For pretrained runs include engine/version, exact model artifact, SHA-256, context and output cap. Distinguish manual model execution from a Shortcut returning model output.
