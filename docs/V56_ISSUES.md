# 5.6 preview 3 • Verification register

## Release decision

**Testing only.** All known reproducible failures in the current automated functional matrix have fixes and passing reruns. This does not establish bug-free operation. The stable release is blocked by device verification, a historical accuracy regression across all six students and the missed 2× warm throughput goal. [Measured results](V56_RESEARCH.md)

| Issue or risk | Disposition |
|---|---|
| The initial 5.6 preview could chain per-tier switches | Replaced in the shared app by clearing the package and selecting a tier in the same controller. No Run Shortcut action is emitted. |
| SLM-204 after a Nano Compact answer or enabling Show Token Counts in preview 2 | Reproduced by adding a text extension to the backup filename. Preview 3 uses explicit text filenames, verifies hashes with a constant pattern, retries a stale read once and separates weight, chat and settings errors. The original iPhone provider behavior remains unknown. |
| Lost or damaged state after cancellation | The app verifies the backup before it writes the primary. Invalid inputs, intentional cancel, interrupted primary writes and invalid backup recovery are tested. Native permissions and iCloud file eviction still need testing. |
| Fragile number parsing and comparisons on Dictionary Value | Weights contain numeric JSON rows. Count or typed arithmetic precedes numeric comparisons. Structural validation, zero and −62 checks and token/logit comparisons pass. Device locale behavior remains open. |
| Empty, repeating and invalid generation | Blank text, repeated token IDs, invalid indices and limits have explicit error paths. A valid but factually wrong answer cannot reliably be detected. |
| Missing battery, malformed time or crossing midnight | Refresh is manual. Tests inject missing, malformed and reversed readings. Unsupported metrics show N/A. No macOS or iPhone sensor measurements are attributed to these tests. |
| 5.6 website routed to the prompt dialog instead of the preview | Separate IDs and navigation tests for all five viewport widths. |
| Regression in legacy menu-event records | Retained the pair format. The previous 5.1 and preview 1 family tests pass unchanged. |
| Large workflow, 9,502 actions | Apple archive verification passed. Editor responsiveness, installation limits, runtime action overhead and memory pressure on iOS remain unmeasured. |
| Persistence and session boundaries | Native hard stops can bypass custom error handling. Recovery is bounded, never a guarantee. Avoid concurrent runs that write the same files. The controller stops after 400 dispatch iterations. |
| Historical quality and generalization | Exact-match scores and real failures are public. Small input coverage and the fixed output vocabulary limit usefulness. No medical, safety or high-stakes use. |

## Automated evidence

[macOS and Linux jobs](https://github.com/lolcaken/ShortcutLM/actions/runs/50909058179) checked the Apple certificate chain and archive, compared 9,502 actions after normalizing End If, and ran the shared matrix. The structural checks walk every action and UUID, nested control group, supported parameter schema and output reference scope. Branch tests provide path coverage, without proving correctness of every possible combination or Apple coercion. [App metrics](../benchmarks/56/app.json) · [Test source](../v56/test_app.py)

## Physical iPhone checklist • pending

Use a test device and synthetic messages. Retain 5.1 and avoid altering its files. For each tier run both Compact and Direct. Record OS, device, language, whether Files is local or synchronized, and whether the cache was warm. No screenshots in the repository are claimed as device evidence for this version.

1. Open the signed download, inspect before adding, and allow only required permissions. Confirm that opening the main menu shows no question, download or sensor prompt. Test every Back and Done path and system cancellation.
2. Run Diagnostics & Recovery → Self-test. Require the hash check, zero and −62. Install over Wi-Fi, then test Manual with a correct and a deliberately truncated **copy**. A wrong tier must fail before saving. Verify a recovery copy, then simulate an unavailable primary in a disposable test folder. Confirm repair after restart.
3. Keep both verified copies downloaded. Enable Airplane Mode. Restart the app. In greedy mode ask “hello” and “why is the sky blue”. Compare text with [expected outputs](../benchmarks/56/native.json). Repeat with a comma-decimal locale. Check empty, long, punctuation, emoji and unfamiliar input.
4. Ask “my hat is red”, then “what color is it”. Check that the previous question affects the result. Use /menu, copy, regenerate, start a new chat and continue after relaunch. Check 12-turn rotation, reset confirmation, Session only, Safe Mode and backup recovery with disposable chats. Inspect redacted JSON for prompts before sharing.
5. Interrupt a generation and reopen. Confirm the stage warning and last completed chat. Change students without restarting, check the active label, verify the file and compare the next answer with its own reference. Try all sampling and length choices.
6. Refresh System Status. Compare battery to iOS. Check the verified primary byte count against the manifest. Reopen Status and check that the timestamp stays unchanged until Refresh. Check that unavailable readings do not corrupt chat.
7. Upgrade from preview 2 with existing weights. Enable Settings → Generation → Show Token Counts → Show. Ask a question in Nano Compact, record the counts, enter /menu and finish with Done. Reopen and check the setting and transcript. Cancel a later turn at the reply prompt and confirm the earlier transcript survives. If saving fails, export the redacted report and record the copy and failure reason.
8. Use a screen recording or external stopwatch for five cold launches and ten repeated prompts per student. Separate install time, tap to main menu, submit to visible answer, and displayed generation interval. Shortcuts shows completed answers. First-token latency requires separate instrumentation. Report median and range alongside prompts, generated token counts and failures.
