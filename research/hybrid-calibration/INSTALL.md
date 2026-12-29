# Install ShortcutLM Calibration

Download **ShortcutLM Calibration.shortcut** from the [calibration release](https://github.com/lolcaken/ShortcutLM/releases/tag/calibration-v1). Open it in Files and choose **Add Shortcut**. Keep the name **ShortcutLM Calibration** so the browser can return results through Apple's Shortcuts URL scheme. No Shortcut editor setup or Scriptable installation is required. [Apple's URL scheme guide](https://support.apple.com/en-nz/guide/shortcuts/apd624386f42/ios)

1. Run **Run all supported tests** while online once. Allow Files access and the browser handoff. The native benchmark runs in Shortcuts first. The browser then runs the selected local compute probes automatically. Tap **Return results to ShortcutLM Calibration** and accept the browser's open-app prompt if it appears. This is the user-gesture handoff back to Shortcuts.
2. To measure offline execution separately, let the online page load once so the browser can cache it. Turn on Airplane Mode, disable Wi-Fi, close the browser and run **Offline execution** from Shortcuts. Return the result the same way. A test initiated online reports inconclusive for offline operation. The default browser's ability to relaunch the cached page remains a device test.
3. Use **View and export results → Export JSON**. Choose **On My iPhone** if you want the exported file to stay out of iCloud. Internal records use the local Shortcuts folder as resolved by the iOS Files provider. That folder may sync depending on the device's settings.

## What the menu measures

| Menu | Result |
|---|---|
| Native computation benchmark | Nine native repeat, affine and longer-expression runs with arithmetic checks, elapsed milliseconds when valid and iOS/device model strings when available |
| WASM and SIMD compatibility | Executes both embedded modules and checks 42 and 44 independently |
| WebGPU compatibility | Real compute dispatch and readback, timestamped in the browser, with device limits when available |
| Local binary loading | Creates a 4,096-byte file in origin-private storage, reads it back, verifies every byte and removes the fixture. The page also offers a manual file picker for the earlier model-header test. |
| Memory calibration | A bounded 32 MiB WASM grow-and-touch test. This records touched linear memory, not process RSS or a device limit. |
| Offline execution | Cached page and script check plus local fixture inference under the browser's offline signal. Record whether cellular and Wi-Fi were disabled. |
| Runtime communication | Tests launch plus a nonce-matched JSON return to the named shortcut. Browser elapsed time includes waiting for the return tap. |
| View and export results | Latest native and browser records. Compare run IDs when reading combined results from separate menu selections. |

A browser launch writes inconclusive records before leaving Shortcuts. If the page is unavailable, crashes, is canceled, or never returns, they remain visible. A later browser test replaces the latest browser record. Export a record before running another individual browser test to keep both. Native arithmetic and elapsed time are separate checks. Native timing uses local milliseconds of day. Clock reversal, invalid values and intervals at the timer's resolution are inconclusive.

The browser landing page needs HTTPS once per origin and browser container. Test data is passed in URL fragments or the local Shortcuts URL callback. The page does not send calibration records to a server. A generated file is synthetic and says nothing about a pretrained model's load time. This release is a device calibration tool. No iPhone result is prefilled.

## Build and verification

`python -B research/hybrid-calibration/build_shortcut.py` emits the unsigned workflow on Windows. The dedicated macOS job uses the same Apple CLI signing route as the repository's existing signing scripts. It checks the Apple certificate chain, opens the signed archive and compares the action payload against the compiler output. The local action interpreter simulates the native math, menus, files and callback routing.
