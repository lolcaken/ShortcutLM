# Native-only Shortcuts calibration

The workflow measures repeat overhead, one dependent affine expression per iteration, and one longer expression per iteration. It reports empirical ceilings for the selected workload and device. It does not establish a universal Shortcuts action or compute limit.

## Run without signing on iPhone

Build a new shortcut in the Shortcuts editor and name it **ShortcutLM Native Calibration**. For each test block below, set the variable **State** to Number **1** before the timer. Add an empty **Repeat** for the empty test. For an arithmetic test, place **Calculate Expression** then **Set Variable State** inside Repeat. Insert **State** as a variable token in the expression field. Use Current Date and Format Date with custom pattern `A` and no time style before and after the repeat. Use Show Result after the second timestamp to display the two values and State. You can run one block at a time by changing the repeat count and expression.

| Kind | Repeat body | Final State at 10 | At 100 or 1,000 |
|---|---|---:|---:|
| Empty | No actions | 1 | 1 |
| Affine | `State*0.5+1` | 1.9990234375 | 2 |
| dot8 | `(State*0.5)+(1*1)+(2*1)+(3*1)+(4*1)+(5*1)+(6*1)+(7*1)` | 55.9462890625 | 56 |

Start at 10, then 100, then 1,000. A displayed value may be rounded. If a run stalls, cancel and record the last successful size and elapsed wall time. The longer expression has only one changing term and may be optimized. This is a representative expression test and cannot be converted to hardware FLOPS or model tokens/s.

## Windows-generated reference

`python -B research/hybrid-calibration/build_native.py` emits `ShortcutLM Native Calibration.unsigned.shortcut` alongside the generator. It runs all nine blocks and displays CSV. The file is an unsigned plist. Use the manual recipe above if iOS refuses import. No Mac or signature is needed for the manual recipe.

## Interpret

Compute elapsed milliseconds as end minus start. Discard nonnumeric, zero or negative intervals for rate calculations, and rerun after any clock change or midnight crossing. The clock marks include timing action overhead. Record five repeats per condition and use medians and ranges. Compute iterations/s as 1,000 × iterations / elapsed ms. Report raw throughput first. Only report a blank-adjusted estimate if the empty baseline has sufficient timer resolution and the difference stays positive. At the largest successful run, report duration, result and whether Shortcuts remained responsive. Compare with hybrid end-to-end time separately.
