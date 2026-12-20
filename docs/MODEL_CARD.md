# V1 model card (historical)

See the [V2 report](V2.md) for current estimates, revised workflows and all six models.

Original synthetic English examples only, released with the code. Random seed 42. 507 training pairs and 50 validation pairs shuffled before vocabulary fitting. AdamW, batch 64, initial rate 0.015, cosine decay over 140 epochs, patience 25. Best validation checkpoint by reply and EOS next-token cross entropy. Training seconds include checkpoint I/O in the training loop. Validation uses related templates. Perplexity measures only reply tokens including EOS, and unknown mapping differs across vocabularies.

| Model | V / width / heads / blocks / context | Parameters | Train s | Loss | PPL | JSON bytes | Float32 KV bytes at capacity |
|---|---|---:|---:|---:|---:|---:|---:|
| Nano |128 / 8 / 1 / 1 / 16|2688|2.04|0.628|1.875|54747|1024|
| Micro |158 / 16 / 2 / 1 / 32|7616|2.36|0.543|1.721|153272|4096|
| Experimental |158 / 32 / 2 / 2 / 64|28544|1.98|0.647|1.910|578616|32768|

JSON includes vocabulary. Theoretical KV storage is 2 × context × width × layers × 4 bytes. Raw FP32 weights require four bytes per parameter. Actual Shortcuts object and action memory is unknown.

|Model|Static actions|Estimated steps to first prediction|Mean extra steps per prediction including EOS|CPU single-prompt predictions/s|
|---|---:|---:|---:|---:|
|Nano|1983|814|626.5|6861|
|Micro|2616|1363|1030|5863|
|Experimental|3776|4733|2845|3362|

Greedy hello with no assistance, comparing limits 1 and 5. CPU numbers are sequential PyTorch calls for one prediction including tokenization over 300 trials. No device timing. Native-file harness vs PyTorch maximum absolute logit discrepancy below 0.000003 on tests/check.py, tolerance 0.0002. Tests include full context, greedy, fixed sampling draw, unknown words, output decoding, causal invariance, settings and damaged exports.

Six exploratory prompts in benchmarks/probes.txt informed development. Seven separate final prompts in benchmarks/holdout.txt had no exact training or validation prompt overlap. Nano and Micro matched 3/7, Experimental 2/7. All failed the final grammar, arithmetic, logic and common-sense prompts. Shared templates and tiny samples limit inference. Nano produced tokyo for “the capital of japan” but no for “a coat in ice gets”. The optional symbolic sum has a separate fixture only. All language scores exclude it.

Symmetric per-tensor quantization used 8 or 4 bits. Raw first-token argmax agreement on validation was 45/50, 48/50, 50/50 for INT8 and 30/50, 35/50, 38/50 for INT4 in table order. benchmarks/quant.txt gives logit error, estimated packed bytes including scales and CPU conversion time from int8 containers. INT4 nibble unpacking and native latency were not measured. Keep floating constants for fidelity.
