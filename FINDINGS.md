# Findings

Paper: Sawada and Goyal, "Train It and Forget It: Merge Lists are Unnecessary for BPE Inference in Language Models", EMNLP 2025 (arXiv 2508.06621v1). The question tested here was sealed before the evaluation run: does the character-level prompt perplexity gap shrink by more than 0.25 nats per token from Qwen2-0.5B-Instruct to Qwen2-1.5B-Instruct? Both models use a tokenizer file that is byte-identical to the one in the paper's Qwen2-7B-Instruct.

## Primary result
- The gap grows instead of shrinking. For each prompt, g is the log per-token perplexity of the character-level encoding minus that of the standard encoding, and delta is g at 1.5B minus g at 0.5B. Over 30 of 30 evaluation prompts the median delta is +0.622 nats (percentile bootstrap 95% interval 0.471 to 0.732).
- 26 of 30 deltas are positive and 4 of 30 are negative (two-sided sign test p = 6e-5), so the protocol's sign floor of 21 of 30 is met.
- The sealed target was an interval upper bound below -0.25 nats. The target is missed, the verdict is "grows", and the hypothesis is not supported.
- The median g is 6.41 nats at 0.5B and 6.86 nats at 1.5B. At 1.5B, 0 of 30 prompts have g below 0: no prompt scores lower with character level than with standard.
- Evidence: actual local execution, then a separately implemented local validation (37 of 37 checks pass, 9 of 9 planted corruptions rejected) and a clean rerun (180 of 180 total NLL values identical, same verdicts).

## Control
- Every gap is taken against the standard encoding of the same prompt under the same model, so prompt difficulty cancels.
- Left to right encoding has about the same token count as standard (163.6 against 163.9 tokens on the development slice). Its median delta is +0.008 nats (95% interval -0.024 to 0.023), and the whole interval lies inside the 0.25 nat margin. Left to right does not show the growth, so it is specific to character level.

## What failed
- Mechanism check, not supported. The hypothesis was that a larger model puts more probability on the single next character inside a word, so the drop from 0.5B to 1.5B in mean NLL of word-internal characters should exceed the drop for word-initial characters. The median of (word-internal drop minus word-initial drop) is -0.556 nats (95% interval -0.705 to -0.436), and 3 of 30 prompts are positive. Word-initial characters gained more from the larger model than word-internal ones.
- Baseline fidelity, one miss. On the 30 development prompts, 7 of 8 distance value checks against Table 3 fall within tolerance and 3 of 3 orderings hold. Merge Shuffle Edit is 0.857 against the paper's 0.959 (tolerance 0.05). The paper gives neither the shuffle semantics nor the seed (ours is seed 0), and merge shuffle is outside the primary endpoint.
- Baseline perplexity at 0.5B does not show the Table 3 ordering. Table 3 reports a per-token perplexity of 58.212 for character level against 83.798 for standard, with Qwen2-7B-Instruct on 5,899 S2ORC prompts. With Qwen2-0.5B-Instruct on our 30 development prompts, the mean is 15,046.68 for character level against 21.93 for standard, and 30 of 30 prompts score higher with character level. This is why the sealed question is about model size.
- Sealed analysis gap. The sealed analysis script set its verdict from the bootstrap interval alone and left out the protocol's sign floor. AMENDMENT-1.md, written before any evaluation score was read, applies the floor in a separate script and output directory. The verdict is "grows" with and without the floor.
- The first clean rerun attempt stopped before any model call because the shell did not split an environment prefix. Its log is kept, and it wrote no output.

## Limits
- Model size: two sizes, 0.5B and 1.5B. The paper's number is at 7B, which was not run here, so these results do not say what the ordering is at 7B. Two sizes give a direction, not a trend.
- Perplexity definition: the paper does not state its normalization or conditioning. Ours is exp(total NLL / tokens) after one `<|endoftext|>` start token, float32 on CPU. Another definition could order the encoders differently.
- Text: the paper's S2ORC prompts are not released. Ours are the first five sentences of arXiv abstracts (CC0 metadata) from March 2024, 6 categories with 5 evaluation prompts each, disjoint from the 30 development prompts. There is no cluster adjustment.
- Encoders: no official code exists, so all encoders are separately implemented. The hand-written merge encoder matches the Hugging Face encoder on 33 of 33 test texts, and no run had a decoding mismatch.
- Sample size: n = 30 was planned for a 95% half-width of about 0.23 nats, from a development-slice standard deviation of g of 0.457 nats and an assumption of no correlation between sizes.
- Validation scope: the validator did not check the per-token NLL values (not stored) or the word-initial mask itself, only the mask's consistency with total NLL.

## Unrun
- Out of scope: the 7B model, the S2ORC prompts, the truncation and random deletion rows of Table 3, and the paper's downstream tasks (ARC, MMLU, WMT, S2ORC generation).
- Secondary measures from the protocol: per-category medians of delta and bits per byte medians for the three encoders. The sealed script does not compute them. Untested command, from the package folder:

```
environment/.venv/bin/python -c "import json,math,statistics as st; R={z:{r['arxiv_id']:r for r in map(json.loads,open('results/extension/%s/per_prompt.jsonl'%z))} for z in ('0.5B','1.5B')}; g=lambda r:math.log(r['encoders']['character_level']['per_token_ppl'])-math.log(r['encoders']['standard']['per_token_ppl']); C=sorted({r['category'] for r in R['0.5B'].values()}); print({c:st.median([g(R['1.5B'][i])-g(r) for i,r in R['0.5B'].items() if r['category']==c]) for c in C}); print({z:{e:st.median([r['encoders'][e]['bits_per_byte'] for r in R[z].values()]) for e in ('standard','character_level','left_to_right')} for z in R})"
```
