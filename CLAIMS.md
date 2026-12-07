# Claims

Every sentence and number meant for the site or the email, with its evidence label and source. The machine-readable copy is `claims.json` (same ids). Paths are relative to the package folder.

| Id | Claim | Label | Evidence |
|---|---|---|---|
| C1 | Across 30 arXiv prompts, the character-level perplexity gap grew from Qwen2-0.5B-Instruct to Qwen2-1.5B-Instruct: median change +0.622 nats per token (95% interval 0.471 to 0.732). | separately implemented local validation | `results/extension/analysis.json` (primary), `results/extension-validation.json` (recomputed), `results/rerun.json` |
| C2 | 26 of 30 prompts had a positive change and 4 of 30 a negative one (two-sided sign test p = 6e-5), meeting the protocol's sign floor of 21 of 30. | separately implemented local validation | `results/amendment-1/sign_floor.json`, `results/extension-validation.json` |
| C3 | The sealed target, an interval upper bound below -0.25 nats, was missed: the verdict is that the gap grows, and the hypothesis that it shrinks is not supported. | separately implemented local validation | `PROTOCOL.md` (Primary endpoint), `results/amendment-1/sign_floor.json` |
| C4 | The median gap was 6.41 nats at 0.5B and 6.86 nats at 1.5B, and 0 of 30 prompts scored lower with character level than with standard at 1.5B. | separately implemented local validation | `results/extension/analysis.json`, `results/extension-validation.json` |
| C5 | Control: left to right encoding, with about the same token count as standard on the 30 development prompts (163.6 against 163.9 tokens), changed by a median of +0.008 nats (95% interval -0.024 to 0.023), inside the 0.25 nat margin. | separately implemented local validation | `results/extension/analysis.json` (control), `results/baseline/summary.json` (token counts) |
| C6 | The proposed mechanism was not supported: word-internal characters gained less from the larger model than word-initial ones, median difference -0.556 nats (95% interval -0.705 to -0.436), positive for 3 of 30 prompts. | separately implemented local validation | `results/extension/analysis.json` (mechanism), `results/extension-validation.json` |
| C7 | On 30 development prompts, Qwen2-0.5B-Instruct gave character-level prompts a mean per-token perplexity of 15,046.68 against 21.93 for standard, higher on 30 of 30 prompts; Table 3 of the paper reports 58.212 against 83.798 with Qwen2-7B-Instruct on 5,899 S2ORC prompts. | actual local execution (the 58.212, 83.798 and 5,899 are quoted from Table 3, not measured) | `results/baseline/summary.json`, `BASELINE_FIDELITY.md`, `SOURCES.md` |
| C8 | Against Table 3's distance columns, 7 of 8 value checks fell within tolerance and 3 of 3 orderings held; Merge Shuffle Edit was 0.857 against the paper's 0.959. | actual local execution | `results/baseline/summary.json`, `BASELINE_FIDELITY.md` (Verdict) |
| C9 | The sealed analysis script left out the protocol's sign floor; an amendment written before any evaluation score was read applies it, and the verdict is unchanged. | actual local execution | `AMENDMENT-1.md`, `results/amendment-1/sign_floor.json` |
| C10 | A separately written validator recomputed the results from the raw run files: 37 of 37 checks passed and 9 of 9 planted corruptions were rejected. | separately implemented local validation | `results/extension-validation.json` |
| C11 | A clean rerun reproduced 180 of 180 total NLL values exactly, with the same primary and mechanism verdicts. | clean rerun | `results/rerun.json` |
| C12 | The separately written merge encoder matched the Hugging Face encoder on 33 of 33 test texts. | actual local execution | `tests/test_bpe_study.py` (3 sample texts plus the 30 development prompts) |
| C13 | The evaluation cohort was 30 prompts, the first five sentences of March 2024 arXiv abstracts (CC0 metadata), 5 in each of 6 categories, fixed before the seal. | locally frozen | `PROTOCOL.md` (Evaluation cohort), `results/freeze.json`, `data/prompts.jsonl` |
| C14 | The 7B model, the S2ORC prompts, the truncation and random deletion rows and the downstream tasks were not run. | unrun | `PROTOCOL.md` (Validation scope), `GAP.md` |
| C15 | Per-category medians and bits per byte medians from the protocol's secondary measures are unrun. | unrun | `PROTOCOL.md` (Secondary measures); absent from `results/extension/analysis.json` |

## Framing
The result differs from Table 3 in setup: two smaller models of the same family, public arXiv text in place of the unreleased S2ORC prompts, and a stated per-token perplexity where the paper gives no definition. It is not a test of Table 3 at 7B, and the site and email present it as a scale question, not as a correction of the paper.
