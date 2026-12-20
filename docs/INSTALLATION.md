# Install on iPhone

1. In Safari, [download Diagnostic](https://raw.githubusercontent.com/lolcaken/ShortcutLM/main/shortcuts/release/Diagnostic.shortcut). Find the file in Files → Downloads and tap it. Review the actions and select Add Shortcut if offered.
2. Run it in Shortcuts. The expected result is ID 69, logit near 9.669 and the word hello.
3. [Download Nano](https://raw.githubusercontent.com/lolcaken/ShortcutLM/main/shortcuts/release/nano.shortcut) and repeat. Test hello with limit 5 and the remaining settings set to zero.

These copies in shortcuts/release were signed via [Shortcuty](https://github.com/Shortcuty/Signing-Server-API-Documentation) using the public workflows. No Apple ID credentials were provided. iPhone import is pending. If import fails, record the exact alert and iOS version. Do not disable device security controls.

## Optional local signing on a Mac

Use a clean output directory for your own builds. Move the supplied shortcuts/release folder aside first.

The files in shortcuts/generated are unsigned binary property lists. Do not expect Files to import them directly. GitHub hosted macOS runners lack the iCloud session required for local signing. Even successful signing would leave schema compatibility untested.

1. On a trusted Mac with Shortcuts, inspect the source and run `shortcuts help sign`. Run `bash scripts/sign.sh` from the root. This invokes `shortcuts sign -m anyone -i INPUT -o OUTPUT` for each workflow following Cherri signing.go. Anyone mode permits sharing. Keep the files private as desired. Check errors before proceeding.
2. AirDrop the signed Diagnostic file from shortcuts/release to the phone. Open in Shortcuts, inspect the actions and add it if accepted. Run in the foreground. Expect one-based ID 69, maximum logit about 9.669 and word hello. Stop if an action is missing, the expression fails or results differ substantially. Record OS build, language, failed action and displayed value.
3. Try signed Nano next in airplane mode. Use the README settings. Time launch after the final input through display with a stopwatch. Compare limits 1 and 5 over several runs and record output and EOS. The display includes positions and date endpoints, which may be coarsely formatted. Do not infer speed from the Python interpreter.
4. Choose another installed model by name. Use a positive temperature up to 5 to sample, zero for greedy. Use whole positive limits no larger than context. Memory 0 starts fresh, 1 saves, 2 reads a prior text file and saves the extended transcript, 3 reads only. Choose On My iPhone in the picker. Saved text is plaintext. Delete files separately to erase them. Prompt plus transcript must fit context minus two words. A short excerpt can be pasted instead. Optional arithmetic 1 displays a separate sum for an exact digits plus digits prompt, e.g. 2 plus 3. Neural generation still runs. Cancel from Shortcuts.

## Signing custom builds from a phone

I found no verified Apple iPhone-only local signing command. Cherri documents third-party signing servers and a browser playground. A possible phone-only path requires a trusted signer explicitly accepting raw unsigned plist uploads, returning an Apple-signed file that can be opened in Files. Verify the service accepts this format before uploading, review its privacy terms and inspect the returned actions. The generator is Python and cannot be pasted into a Cherri editor. Shortcuty was used for this release. Without a trusted signer, obtain a signed copy or iCloud Shortcuts link from a trusted Mac owner after they import it. Installation may require networking.

[macOS verification](https://github.com/lolcaken/ShortcutLM/actions/runs/50672931679) checked the Apple certificate chain and archive signature, extracted Shortcut.wflow and compared all actions. The comparison ignores only an added WFInput on End If delimiters. This does not test device behavior.
