# ShortcutLM 5.6 Linked · Experimental

[Download the complete iPhone installation ZIP](https://raw.githubusercontent.com/lolcaken/ShortcutLM/main/downloads/v5.6-recovery/ShortcutLM-5.6-Linked-Experimental.zip)

**Keep Preview 4 installed.** Linked is a separate experiment. It has not qualified for the V5.6 final release. It can give unrelated replies, repeat explanations and invent personal details. Use fictional test information.

## Install on iPhone

1. Open the ZIP link in Safari and tap **Download**. If it opens a preview, use **Share → Save to Files**. In **Files → Downloads**, tap the ZIP once to extract it. Keep the extracted folder under **On My iPhone** so the files are available offline.
2. In that folder, tap **FamilyLinked56.shortcut**. Review its actions and choose **Add Shortcut**. Keep the existing Preview 4 shortcut if prompted.
3. Run **FamilyLinked56** in Shortcuts. Spark is the default. To try the new Orbit decoder, choose **Model Manager → Switch Model → Orbit**. Return to the main menu.
4. Tap **New Chat**. If the shortcut asks how to load the model, choose **Manual** and select **Orbit.linked.weights.txt** from the extracted folder. Allow Shortcuts access to the selected file and its storage when prompted. A verified cached model can skip this step.
5. After verification, enter a short message and tap **Done**. Use the next prompt to continue. Enter `/menu` for reply options. Choose **New Chat** to clear the current conversation.

## Files that work with this shortcut

The ZIP includes every model below. Only one is active at a time. Switching models starts a new context.

| Model | Select this file in Files |
| --- | --- |
| Spark | [Spark.dialogue.weights.txt](https://raw.githubusercontent.com/lolcaken/ShortcutLM/main/downloads/v5.6-recovery/Spark.dialogue.weights.txt) |
| Orbit | [Orbit.linked.weights.txt](https://raw.githubusercontent.com/lolcaken/ShortcutLM/main/downloads/v5.6-recovery/Orbit.linked.weights.txt) |
| Zenith | [Zenith.dialogue.weights.txt](https://raw.githubusercontent.com/lolcaken/ShortcutLM/main/downloads/v5.6-recovery/Zenith.dialogue.weights.txt) |

[Signed shortcut only](https://raw.githubusercontent.com/lolcaken/ShortcutLM/main/downloads/v5.6-recovery/FamilyLinked56.shortcut) · [Download checksums](https://raw.githubusercontent.com/lolcaken/ShortcutLM/main/downloads/v5.6-recovery/SHA256SUMS.txt)

If Safari displays a text file, touch and hold its link and select **Download Linked File**. Editing or re-saving text can break verification. Orbit requires the Linked weights. Older Orbit.dialogue.weights.txt and Preview 4 weights are incompatible. Spark and Zenith intentionally use the dialogue filenames.

## Recovery and privacy

- If verification fails, select **Model Manager → Repair or Reinstall** and choose the matching original file again. Use **Diagnostics & Recovery → Verify Model** to recheck it. Never disable verification or change security settings to bypass an import failure.
- The installed model runs locally with native Shortcuts actions. Keep locally stored weights downloaded. Files providers such as iCloud Drive may sync files or evict them from the device.
- Session-only chat is the default. Optional auto-save retains current and previous chats in Shortcuts storage. Use **Settings → Reset & Recovery → Clear Chat History → Clear Both Copies** to clear those stored copies. Preview 4 remains separate.
- To roll back, run the original Preview 4 shortcut with its original weights.

## Verification and attribution

The signing service returned an AEA1 file. Its certificate chain passed verification against the pinned Apple root. The pre-sign workflow matched the Python reference on 35 simulated turns. Signed payload comparison on macOS, physical iPhone installation, offline behavior and device performance remain unverified.

The folder's SHA256SUMS.txt covers the ZIP and the individual downloads. The copy inside the ZIP covers its extracted files. The ZIP also includes the project license, Apache 2.0 license and model attribution. Linked uses modified Preview 4 students with updated memory and continuation layers. Orbit switches between two learned decoder banks depending on whether a preceding turn is available.
