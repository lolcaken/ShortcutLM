# Physical iPhone tests

Record the model of iPhone, exact iOS version/build, locale, host/app version, power mode, network state and approximate free storage. Start with the screen awake and the phone cool. Run each probe independently. Report **pass**, **failed**, **blocked by setup**, or **interrupted**. Preserve the exact result or error. For a reload or termination, record the last visible progress and whether the OS showed a message.

## Open the local page

Transfer `probes.html` and `fixture-model.json` to **On My iPhone**. Install the existing Scriptable app if using that host. Paste `host.scriptable.js` into a new Scriptable script, run it in Scriptable, and select the HTML in Files. This reads the page into a WebView and denies external requests. A Files preview alone may display HTML without executing scripts. To compare Safari, serve the same file from an HTTPS origin Safari already trusts, if one is available. That serving method is a browser capability check. Run the local Scriptable path for cold offline verification.

| Probe | Run and expected result |
|---|---|
| Scalar WASM | Tap **WASM scalar**. It must instantiate and return 42. |
| SIMD | Tap **WASM SIMD**. It must execute vector addition and extract 44. Run independently even if scalar was blocked. |
| WebGPU | Tap **WebGPU compute**. Pass requires a real dispatch and readback of 42. Record the device limits and secure-context flag. A denied or unavailable adapter in one host leaves other hosts open. |
| Files and model loading | Pick `fixture-model.json` in the page and tap **Read selected file**. Scores must be `[5,-1]`. Optionally choose an actual local GGUF and repeat. Expect a header version, tensor count and file size. The header reads 24 bytes. Full pretrained import is tested below. |
| Memory | Start at 32 MiB. The test grows one WASM memory and touches it in 16 MiB steps. Record the last attempted and successful steps and whether it reloaded, threw or completed. Reload the page between targets. Increase manually to 64, 128 and up to 256 MiB only as needed. The last pass is a lower bound on touched linear-memory capacity for this probe. It does not report RSS, GPU memory or safe model size. A screen recording can preserve the last line on termination. |
| Offline inference | After initial setup, turn on Airplane Mode and verify Wi-Fi is off. Force-quit Scriptable, reopen it and load the local HTML again. Run **Bundled offline inference** and **Read selected file** with the fixture. Both must return `[5,-1]`. Record the cold launch and any network or permission prompt. The online flag is diagnostic only. |

## Shortcuts communication

Create a separate shortcut called **ShortcutLM Echo Calibration**. Add these actions in order.

1. **Text** with `{"v":1,"nonce":"device-test-01","payload":"hello مرحبا 🌲"}`. Paste the text using an editor that preserves UTF-8 or type a short ASCII value for the first run.
2. **Current Date**.
3. Scriptable **Run Inline Script**, if exposed. Paste `echo.scriptable.js` and pass the Text action as the shortcut parameter. Alternatively save that script in Scriptable and use the installed version's **Run Script** action with the same parameter. Record the exact action and any foreground requirement.
4. **Current Date**, then **Show Result** for the script output. For subsecond timing, format both dates as custom `A` after the second date and subtract the first value from the second. Also record raw start and end if available.

Pass requires `ok: true` with the same nonce and Unicode payload returned to the original Shortcut. Test an empty parameter and malformed JSON for `invalid_input`. Repeat in Airplane Mode after reopening the app and record whether it prompts or switches apps. Record five cold/first runs where practical and ten repeated runs. Report median and range separately. `script_ms` measures script work and the two Shortcuts timestamps include action startup and return. Reject reversed timestamps. Test larger synthetic inputs only after the small echo passes.

The transport script uses the installed [Scriptable argument API](https://scriptable.app/docs/reference/args/) and [output API](https://scriptable.app/docs/reference/script/). Its result qualifies echo transport. It does not measure WebView inference or attest background execution.

## Existing pretrained engine control

1. Use an already installed GGUF inference engine where possible, or install an existing app such as PocketPal AI during online setup. Pick SmolLM2-135M-Instruct in Q4_K_M as the first test because it has a small file and a known source model. The conversion below is published by a third party. Record the selected file's revision, bytes and SHA-256 on Windows using `Get-FileHash -Algorithm SHA256 -LiteralPath <path>`. Transfer the complete file to **On My iPhone** and import it with the app's local model picker. [PocketPal source and usage](https://github.com/a-ghorbani/pocketpal-ai) · [Quantized artifact](https://huggingface.co/bartowski/SmolLM2-135M-Instruct-GGUF) · [Original model](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct)
2. Use a 512-token context and 24-token output cap if the engine exposes those settings. Use greedy decoding where available. Record the actual context, cap, engine options and version. Turn on Airplane Mode, turn off Wi-Fi, force-quit and relaunch. Load the model and ask `The box contains a red ball. What color is the ball? Reply in one word.` The expected semantic answer is red. Record the full synthetic output, load result, time to visible response and any app-reported token timing. Treat a weak answer as a quality observation separate from successful offline execution.
3. Repeat with `Say hello in one short sentence.` to distinguish a usable text generation path from a lucky exact match. Record warm versus cold, crashes and any model download prompt. Consider Qwen2.5-0.5B only if the smaller control runs and a second tier is needed. Use actual model metadata and terms.
4. If the installed app exposes a suitable Shortcuts action, independently exercise a synthetic prompt offline and check that it returns output to the invoking Shortcut. Record the action name and installed version. Otherwise classify the app result as a manual engine control.

Website demos or a warm cached tab cannot substantiate an offline deployment path without a cold reboot/relaunch test with all dependencies present. This delivery bundles no engine or weights.
