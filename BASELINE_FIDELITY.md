# Baseline fidelity

Written 2026-12-02 before the baseline ran. The authors release no code, outputs or logs for Table 3, so the baseline is the smallest run that can show the reported ordering, on the development slice only (30 prompts, 5 per arXiv category).

## Reported
Table 3 of Sawada and Goyal (EMNLP 2025; arXiv 2508.06621v1, `data/experimental_results/prompt-metrics.tex` in the source bundle), means over 5,899 S2ORC prompts (first five sentences of each paper), each alternative encoding compared with the standard merge-based encoding, model Qwen-2-7B-Instruct:

| Encoder | Jaccard | Levenshtein | Edit | Perplexity |
|---|---|---|---|---|
| Standard | 0.000 | 0.000 | 0.000 | 83.798 |
| Left to right | 0.226 | 29.645 | 0.165 | 95.891 |
| Maximal Comp. | 0.196 | 24.740 | 0.139 | 155.751 |
| Merge Shuffle | 0.918 | 692.000 | 0.959 | 131.400 |
| Character-level | 0.925 | 796.987 | 0.964 | 58.212 |

The truncation and random deletion rows are not reproduced.

## Ours
- Prompts: first five sentences of arXiv abstracts (CC0 metadata), 6 categories, March 2024 submissions, not S2ORC full text. Development slice only: 30 prompts.
- Tokenizer: byte-identical to the paper's (sha256 f7c9b2db...), so the three distance columns measure the same thing on different text.
- Encoders: separately implemented from Section 2.3, Algorithm 1 and Section 3.2. Merge shuffle uses seed 0; the paper's seed is not given.
- Metric definitions the paper does not give, chosen here: Jaccard distance over token-ID sets; Levenshtein over token-ID sequences with unit costs; Edit is Levenshtein divided by the longer sequence length. The last choice is consistent with Table 3 (Levenshtein 796.987 at Edit 0.964 implies about 827 character tokens against about 180 standard tokens, and Left to right gives 29.645 / 0.165, about 180).
- Perplexity: Qwen2-0.5B-Instruct (same tokenizer) instead of the 7B model; per-token perplexity of the prompt tokens after one `<|endoftext|>` start token, averaged over prompts. The paper does not state its normalization or conditioning.

## Tolerance
Stated before running. The distance columns pass if every line holds:
- Edit: Left to right within 0.10 of 0.165 and Maximal Comp. within 0.10 of 0.139; Merge Shuffle within 0.05 of 0.959 and Character-level within 0.05 of 0.964.
- Jaccard: Left to right within 0.10 of 0.226, Maximal Comp. within 0.10 of 0.196, Merge Shuffle within 0.05 of 0.918, Character-level within 0.05 of 0.925.
- Ordering of the means on Edit, Jaccard and Levenshtein: Maximal Comp. below Left to right, both below Merge Shuffle and Character-level. Absolute Levenshtein values scale with prompt length and are not compared.

The perplexity column is a scale question, not a pass or fail item: at 0.5B we report whether the reported ordering (Character-level below Standard, Standard below Left to right and Maximal Comp.) holds.

## Verdict
Filled 2026-12-02 after the run (actual local execution; `results/baseline/per_prompt.jsonl`, `results/baseline/summary.json`, receipt `results/receipts/baseline.json.gz`; 30 of 30 prompts, every encoding decoded to the same text).

| Encoder | Jaccard | Levenshtein | Edit | Per-token perplexity (0.5B) |
|---|---|---|---|---|
| Standard | 0.000 | 0.00 | 0.000 | 21.93 |
| Left to right | 0.163 | 14.67 | 0.088 | 37.88 |
| Maximal Comp. | 0.121 | 11.07 | 0.065 | 30.52 |
| Merge Shuffle (seed 0) | 0.891 | 319.53 | 0.857 | 524.12 |
| Character-level | 0.933 | 772.47 | 0.969 | 15,046.68 |

- Distance columns: 7 of 8 value checks within tolerance and 3 of 3 orderings hold (Maximal Comp. below Left to right below Merge Shuffle below Character-level on Jaccard, Levenshtein and Edit). The one miss is Merge Shuffle Edit, 0.857 against 0.959 (a 0.102 gap, tolerance 0.05). Our shuffle ranks the shuffled merges and lets a merge fire once its inputs exist; applying each shuffled merge once in list order would leave more pieces unmerged. The paper gives neither its semantics nor its seed. Decision: not fixed; merge shuffle is outside the primary endpoint and the gap is reported as a discrepancy.
- Within tolerance for the tokenizer result: yes, except Merge Shuffle Edit.
- Perplexity at 0.5B: the reported ordering does not hold. Both compression encoders are above standard, as in Table 3, but their order is swapped (Maximal Comp. 30.52 below Left to right 37.88; the paper has 155.751 above 95.891), and character level is the highest of the five, not the lowest: 30 of 30 prompts score above standard, median gap 6.53 nats per token. Character-level word-internal characters cost a median 10.38 nats more than word-initial ones. This changed the design before the seal (IDEAS.md, PROTOCOL.md).
- Cost: 5.62 s per prompt for 5 encoders on average; the heavy command took 274 s of wall time including model load and any wait for the heavy lock.
