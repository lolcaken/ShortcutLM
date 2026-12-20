# ShortcutLM Fast

For the shortest run, start with NanoFast. Each Fast workflow asks one question, generates at most five words greedily, and shows one result. It uses no account, runtime server, third-party app or VM. The V2 workflows remain available for temperature, transcript files, optional arithmetic and longer replies.

## Action cost and accuracy

| Fast build | Parameters | Static actions | Complete hello reply, V2 → Fast | Fewer actions | Main /352 | Transfer /60 | Fresh /48 |
|---|---:|---:|---:|---:|---:|---:|---:|
| NanoFast | 17,753 | 238 | 5,655 → 267 | 95.3% | 307 | 20 | 31 |
| MicroFast | 35,497 | 368 | 22,209 → 431 | 98.1% | 317 | 23 | 33 |
| ExperimentalFast | 70,985 | 628 | 40,186 → 759 | 98.1% | 314 | 29 | 37 |

Both versions produce “hello there” for hello in the local harness. Counts include prompt processing, control flow and displaying the result, using V2 limit 5 and all other numeric options zero. The old first-token counts are a different metric. For “what color is grass”, all six return green with estimated V2 → Fast counts of 6,737 → 370, 28,318 → 628 and 50,455 → 1,144. The reference run for that V2 example used a fixed sampling draw at temperature 0.7, so it includes extra sampling work.

These are **interpreter estimates**. A dictionary parse, calculation and variable update each count as one action even though they take different amounts of time. No iPhone latency, sustained throughput or compatibility has been measured for these builds. Shortcuts may spend substantial time opening files or parsing the embedded weight table. Run from the Shortcuts library outside the editor, start with a short question and time from submitting until the result appears.

## What changed

The new models are small autoregressive diagonal recurrent networks trained from scratch. The state starts at zero. For each recognized token and each channel, the graph computes h = gate × h + offset. The compiler folds the learned gate sigmoid and scale into the export. The first recognized word initializes the state directly from its learned offsets. Each token fetches a single table row. Unknown tokens leave the state unchanged. Inputs allow 1–24 ASCII alphanumeric word runs. All-unknown inputs receive an explicit message.

The output layer projects ReLU(h) to nine binary logits. Eight sign decisions encode a zero-based index into 201 possible output words. The ninth predicts whether to stop after that word. A valid nonfinal word feeds back through a separate learned output-token embedding. There is no whole-prompt lookup. The conditional distribution uses independent Bernoulli bits, trained with binary cross entropy and teacher forcing. Some combinations are invalid. An invalid code ends generation or displays a diagnostic when no word was emitted. Repeated words and incorrect answers remain possible.

Each final run sampled 5,500 batches of 192 prefix/target pairs from 15,207 original synthetic QA examples, with inverse-frequency weighting, gradient clipping, AdamW and cosine learning-rate decay. The V2 synthetic training split was augmented with new forms and combinations. No public language pretraining or V2 checkpoint was used for Fast. The three runs processed 7,247,647 / 7,248,004 / 7,247,419 nonpadding prefix positions, including repeats. Checkpoints selected by teacher-forced validation decisions and loss were steps 5500 / 5250 / 5250. Per-model JSON includes timing and folded weights.

## Generalization limits

On the [main suite](../benchmarks/fast-main.tsv), V2 scored 216, 328 and 348. NanoFast improved, while MicroFast and ExperimentalFast lost 11 and 34 matches. Single-object color recall was especially weak, with 5, 10 and 12 correct out of 44. The [transfer suite](../benchmarks/fast-transfer.tsv) improved from 9, 21 and 19 to 20, 23 and 29. ExperimentalFast had one invalid initial code. Invalid initial codes score as empty answers. No test prompt was included verbatim in training. Those suites informed development and some task patterns are closely related to training.

On [48 fresh prompts](../benchmarks/fast-fresh.tsv) written before evaluating the final builds, [V2](../benchmarks/fast-v2-fresh.tsv) scored 9, 24 and 15. These are small template-based probes. Scores do not measure general conversational ability. All 144 Fast workflow replays matched the folded reference on those prompts. See [audit](../benchmarks/fast-audit.txt) and the per-model JSON files for arithmetic comparisons and action counts.

## Reproduce

Use the Python environment in the README and run these commands from the repository root.

```sh
export PYTHONPATH=.
python fast/train.py   # optional, overwrites the three Fast training exports
python fast/eval.py
python fast/build.py
python fast/audit.py
python fast/compare.py
```

The optional pilot switch in train.py replaces the final weights and should only be used in a separate checkout. Compilation produces unsigned files. The distributed signed copies were submitted to Shortcuty for signing. No questions from users were transmitted. See the [installation guide](INSTALLATION.md) for local signing.
