# Install on iPhone

## 5.6 shared test preview

[Install, choose a model and chat](V56.md) · [Known issues and test checklist](V56_ISSUES.md)

Keep 5.1 installed. The 5.6 workflow uses its own settings and automatically saves readable chats in the Shortcuts folder unless you choose Session only.

## 5.1 release candidates

[Installation, diagnostics and local model packages](V51.md) · [Signed 5.1 release](https://github.com/lolcaken/ShortcutLM/releases/tag/v5.1.0-rc.1)

## NanoV5 preview (historical)

An iPhone reported zero decoded weights on the preview. Use 5.1 for retesting.

1. Download [NanoV5](https://github.com/lolcaken/ShortcutLM/releases/download/v5.0.0-preview.1/NanoV5.shortcut) in Safari. Open the file in Files, review the actions, and choose Add Shortcut. No iCloud account credentials should be supplied to a signing website.
2. Run the newly imported shortcut. Choose Diagnostics. Expect a numeric result of −62. This checks the packed numbers and basic arithmetic.
3. Choose Chat with AI and type `hello`. The reference says `hello there`. Try Ask again → `my hat is red` → Follow up → `what color is it`. The reference answers `red`. The initial statement itself may get a poor reply.
4. In Settings, use 16 words for everyday testing. Higher limits add loop overhead. Chat history and settings disappear on exit. Only the previous user question is included on Follow up. Use Done to end the session.

If iOS reports Math error, record the action, input language and diagnostic result. Archive verification does not test execution. Keep your prior copy for comparison.

## V4.1

Download [NanoV4](https://github.com/lolcaken/ShortcutLM/releases/download/v4.1.0/NanoV4.shortcut) in Safari. Open it in Files → Downloads, review the workflow and tap Add Shortcut. Launch the newly added NanoV4 from your Shortcuts library. Check that the opening menu says **ShortcutLM 4.1**. Run **Diagnostics** and expect a numeric check of **−62**. Then choose **Chat with AI** and enter `yo`. The reference generates `hello there`. Older installed copies do not update automatically.

[MicroV4](https://github.com/lolcaken/ShortcutLM/releases/download/v4.1.0/MicroV4.shortcut) and [ExperimentalV4](https://github.com/lolcaken/ShortcutLM/releases/download/v4.1.0/ExperimentalV4.shortcut) have larger weight tables. Download the complete signed file from the release, including for Experimental. The files in the parts directory are for automated assembly only. Signature and action verification passed on macOS. Physical iPhone testing is pending.

Settings offers reply length and word counts. Ask again skips the main menu. Chat history lasts until Done or the session limit of 100 menu iterations. The model processes each prompt independently. If Diagnostics fails, record the device language, iOS version and failing action without sharing private messages.

## Fast edition

For the fastest option, download [NanoFast](https://raw.githubusercontent.com/lolcaken/ShortcutLM/e55fdaf61c247f35e15bb457cd376f9040b04677/shortcuts/release/NanoFast.shortcut) in Safari. Tap the file in Files, review it, add the shortcut and run it from the library. Enter `hello`. The harness returns `hello there`. Fast has no setup prompts, persistent memory or arithmetic helper. The [macOS archive check](https://github.com/lolcaken/ShortcutLM/actions/runs/50677058678) verifies all three signed Fast builds. iPhone execution still needs testing.

## Diagnostic and V2

1. In Safari, [download Diagnostic](https://raw.githubusercontent.com/lolcaken/ShortcutLM/85f8873867a88d91c2b3e52c46b478763706afe3/shortcuts/release/Diagnostic.shortcut). Find the file in Files → Downloads and tap it. Review the actions and select Add Shortcut if offered.
2. Run it in Shortcuts. The expected result is ID 69, logit near 9.669 and the word hello.
3. [Download Nano V2](https://raw.githubusercontent.com/lolcaken/ShortcutLM/85f8873867a88d91c2b3e52c46b478763706afe3/shortcuts/release/nano2.shortcut) and repeat. Test hello with limit 5 and the remaining settings set to zero.

These copies in shortcuts/release were signed via [Shortcuty](https://github.com/Shortcuty/Signing-Server-API-Documentation) using the public workflows. No Apple ID credentials were provided. iPhone import is pending. If import fails, record the exact alert and iOS version. Do not disable device security controls.

## Replacing an older workflow

If Calculate displays “Input too long”, use the [rebuilt Experimental V1](https://raw.githubusercontent.com/lolcaken/ShortcutLM/85f8873867a88d91c2b3e52c46b478763706afe3/shortcuts/release/experimental.shortcut) to keep the original weights, or [Experimental V2](https://raw.githubusercontent.com/lolcaken/ShortcutLM/85f8873867a88d91c2b3e52c46b478763706afe3/shortcuts/release/experimental2.shortcut) for the new model. Run the fresh import. Shortcuts can append a number to a duplicate name. The old copy does not update automatically. A shorter question cannot reduce the size of a compiled matrix row. The compiler now splits every long expression, with iOS confirmation pending.

## Optional local signing on a Mac

Use a clean output directory for your own builds. Move the supplied shortcuts/release folder aside first.

The files in shortcuts/generated are unsigned binary property lists. Do not expect Files to import them directly. GitHub hosted macOS runners lack the iCloud session required for local signing. Even successful signing would leave schema compatibility untested.

1. On a trusted Mac, unpack the largest source with `gzip -dc shortcuts/generated/experimental2.shortcut.gz > shortcuts/generated/experimental2.shortcut`. Then inspect the source and run `shortcuts help sign`. Run `bash scripts/sign.sh` from the root. This invokes `shortcuts sign -m anyone -i INPUT -o OUTPUT` for each workflow following Cherri signing.go. Anyone mode permits sharing. Keep the files private as desired. Check errors before proceeding.
2. AirDrop the signed Diagnostic file from shortcuts/release to the phone. Open in Shortcuts, inspect the actions and add it if accepted. Run in the foreground. Expect one-based ID 69, maximum logit about 9.669 and word hello. Stop if an action is missing, the expression fails or results differ substantially. Record OS build, language, failed action and displayed value.
3. Try signed Nano next in airplane mode. Use the README settings. Time launch after the final input through display with a stopwatch. Compare limits 1 and 5 over several runs and record output and EOS. The display includes positions and date endpoints, which may be coarsely formatted. Do not infer speed from the Python interpreter.
4. Choose another installed model by name. Use a positive temperature up to 5 to sample, zero for greedy. Use whole positive limits no larger than context. Memory 0 starts fresh, 1 saves, 2 reads a prior text file and saves the extended transcript, 3 reads only. Choose On My iPhone in the picker. Saved text is plaintext. Delete files separately to erase them. Prompt plus transcript must fit context minus two words. A short excerpt can be pasted instead. Optional arithmetic 1 displays a separate sum for an exact digits plus digits prompt, e.g. 2 plus 3. Neural generation still runs. Cancel from Shortcuts.

## Signing custom builds from a phone

I found no verified Apple iPhone-only local signing command. Cherri documents third-party signing servers and a browser playground. A possible phone-only path requires a trusted signer explicitly accepting raw unsigned plist uploads, returning an Apple-signed file that can be opened in Files. Verify the service accepts this format before uploading, review its privacy terms and inspect the returned actions. The generator is Python and cannot be pasted into a Cherri editor. Shortcuty was used for this release. Without a trusted signer, obtain a signed copy or iCloud Shortcuts link from a trusted Mac owner after they import it. Installation may require networking.

[macOS verification](https://github.com/lolcaken/ShortcutLM/actions/runs/50674598094) checked the Apple certificate chain and archive signature, extracted Shortcut.wflow and compared all actions. The comparison ignores only an added WFInput on End If delimiters. This does not test device behavior.
