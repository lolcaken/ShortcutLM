# Source manifest

| Work | Source and rights | Selected bytes | SHA-256 |
|---|---|---:|---|
| TinyStories V2 GPT-4 train, Ronen Eldan and Yuanzhi Li | [Hugging Face card](https://huggingface.co/datasets/roneneldan/TinyStories/tree/f54c09fd23315a6f9c86f9dc80f725de7d8f9c64), [CDLA Sharing 1.0](https://cdla.dev/sharing-1-0/) | first 33,554,432 | 3a0c076a6b84c43111a7b228780fba4ff93e44841fd95e6e7faf63085c6f73a7 |
| Three Hundred Aesop’s Fables, translated by George Fyler Townsend | [Project Gutenberg 21](https://www.gutenberg.org/ebooks/21), public domain in the USA. Check local copyright law elsewhere. | full UTF-8 text, headers and footer excluded during processing | 48f2d310226e175250988747ba4c81ff832a218b83c141b38c6dc047a25c1958 |

The project distributes training code and learned parameters. Public texts remain in the local cache. v2/data.py pins URLs and checks bytes. A changed Gutenberg edition requires review. No third-party model weights. TinyStories is synthetic. The OpenBookQA mirror was excluded because its metadata lacked a clear license.

Preprocessing lowercases ASCII word runs, excludes contact markers, numbers, selected unsafe words and malformed lengths and deduplicates sentences. It retained 595,252 unique candidate sentences. Filtering is heuristic and cannot guarantee removal of every unsuitable phrase or personal name. No user conversations were used. The separate QA curriculum combines original V1 examples (including its former validation pool) with original procedural examples. The new evaluation supersedes the historical seven-prompt check.

Each model selects task vocabulary first, then fills from public word frequencies. A 368/448/704 word vocabulary including specials gives 3,170,438 / 6,252,255 / 6,860,837 available public sequence positions after excluding sentences above 40% unknown. The first 128 blocks are reserved for foundation validation. Training samples random contiguous windows with replacement. Actual processed counts include repeated tokens, EOS and prompt context. Answer loss masks prompts. Foundation loss masks unknown targets.

The QA generator uses a fixed split, with 9,138 training pairs, 271 validation pairs and 352 separate prompts. Public sentences matching those validation or test prompts are excluded. v2/evaluate.py asserts disjoint encoded question sets for V2. The separate 60-question challenge was written after choosing weights, checks exact prompt separation and never enters training. These are project probes, with shared concepts and many shared answer strings. They do not establish broad intelligence.
