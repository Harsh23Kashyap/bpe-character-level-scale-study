# Protocol: does the character-level perplexity gap shrink with model size?

## Status at registration
UNRUN; locally frozen on 2026-12-02 by `python3 -m prt seal` (results/freeze.json). The development slice (30 prompts) and the 0.5B baseline were seen before the seal (results/exposure-ledger.md); the evaluation cohort was not encoded or scored.

## Question
Table 3 of Sawada and Goyal (EMNLP 2025) gives character-level prompts a lower per-token perplexity than standard prompts at 7B (58.212 against 83.798). With the same tokenizer at 0.5B, character level is far higher (development slice: 30 of 30 prompts, median gap 6.53 nats per token). Does the gap shrink from Qwen2-0.5B-Instruct to Qwen2-1.5B-Instruct, the direction Table 3 needs?

## Hypothesis
A model scores spelled-out words badly when it puts its probability on multi-character continuations inside a word; a larger model of the same family puts more probability on the single next character. Prediction: the per-prompt gap g = log PPL(character level) minus log PPL(standard) is smaller at 1.5B than at 0.5B by more than 0.25 nats, and the drop from 0.5B to 1.5B in mean NLL of word-internal characters exceeds the drop for word-initial characters (mechanism check).

## Data
`data/prompts.jsonl` (sha256 f532036402a1daf346d5baafa6fc1e8df9f9664036642e57b716829be2e4f977): first five sentences of arXiv abstracts (CC0 metadata) from 6 categories (cs.CL, math.PR, astro-ph.GA, q-bio.NC, econ.EM, cond-mat.mtrl-sci), March 2024 submissions, built by `scripts/fetch_prompts.py`. This substitutes for the unreleased S2ORC prompts.

## Evaluation cohort
Rule fixed now: rows with split "eval" and order 5 to 9 in each category, 30 prompts, 5 per category, disjoint from the development slice (order 0 to 4). No prompt is dropped after the seal; a prompt that fails to decode stops the run (Failure handling).

## Methods
Encoders from `src/bpe_study.py`: standard (Hugging Face tokenizers, merge-based), character level (each byte-level character of each pretoken) and left to right (longest vocabulary prefix). Each prompt is scored by each model in float32 on CPU after one `<|endoftext|>` start token; we record every token's NLL, per-token perplexity exp(total NLL / tokens), bits per byte, and for character level the mean NLL of word-initial and word-internal characters. Runs: `scripts/run_extension.py 0.5B`, then `scripts/run_extension.py 1.5B`, then `scripts/analyze_extension.py`.

## Control
The standard encoding of the same prompt scored by the same model, which every gap is taken against, so prompt difficulty cancels. A second contrast, left to right, has about the same token count as standard (163.6 against 163.9 on the development slice) and tells whether the change is specific to character level or applies to any non-standard encoding.

## Primary endpoint
Median over the 30 prompts of delta = g(1.5B) minus g(0.5B), with a percentile bootstrap 95% interval. Numerical target: the upper bound is below minus 0.25 nats (supported).

## Analysis plan
- Independent unit: one prompt (one arXiv abstract); 6 category clusters of 5, with per-category medians reported but no cluster adjustment at this size.
- Minimum detectable effect and sample size: the development-slice standard deviation of g at 0.5B is 0.457 nats; with no correlation between scales assumed, the standard deviation of delta is about 1.414 x 0.457 = 0.65. A 95% half-width of at most 0.25 nats needs n = (1.96 x 0.65 / 0.25)^2 = 26, rounded up to 30 for 5 per category (half-width about 0.23).
- Discordant-pair floor: a direction counts only if at least 21 of 30 prompts share the sign of delta (two-sided sign test p below 0.05).
- Equivalence margin for a tie: plus or minus 0.25 nats; tie if the whole interval lies inside it.
- Method: median and percentile bootstrap, 10,000 resamples, seed 0. Forward passes are deterministic; there is no sampling.
- Inconclusive: the interval crosses minus 0.25 or plus 0.25 without lying wholly inside or outside the margin, or the sign floor fails.
- Mechanism verdict: supported if the median of (word-internal drop minus word-initial drop) is above 0 with its bootstrap interval above 0.

## Secondary measures
g at each size and the share of prompts with g below 0 at 1.5B (the Table 3 ordering); delta for left to right; bits per byte for all three encoders; per-category medians.

## Costs
Estimated, not measured: about 3 s per prompt at 0.5B and 9 s at 1.5B, about 6 minutes for both runs; one 3.1 GB download into the shared cache.

## Rerun tolerance
A clean rerun of either size must reproduce each prompt's total NLL to within 1e-4 relative and the same primary and mechanism verdicts.

## Failure handling
A failed or timed-out run keeps its directory, log and receipt; the correction goes in AMENDMENT-1.md with a new run directory. If the 1.5B run cannot finish in 15 minutes, the 0.5B run is reported alone as descriptive and the primary endpoint is unrun. A decoding mismatch stops the run and is reported as an encoder bug.

## Validation scope
A separate agent recomputes per-token perplexity and bits per byte from total NLL, token counts and bytes in the raw `per_prompt.jsonl` files, then recomputes delta, its interval and the mechanism check without importing producer code. Out of scope: the 7B model, the S2ORC prompts, the merge-shuffle semantics and the downstream task columns.

## Unrun
- Download: `D=<workspace>/cache/models/Qwen/Qwen2-1.5B-Instruct@2ebb13f1f55edeb5bd4b108d0ad589397a6ee4ac; mkdir -p $D && cd $D && for f in config.json generation_config.json tokenizer.json tokenizer_config.json LICENSE model.safetensors; do curl -sSfL -o $f https://huggingface.co/Qwen/Qwen2-1.5B-Instruct/resolve/2ebb13f1f55edeb5bd4b108d0ad589397a6ee4ac/$f; done`
- 0.5B run: `cd <workspace>/toolkit && P=. && python3 -m prt heavy -- $P/environment/.venv/bin/python $P/scripts/with_receipt.py $P/results/receipts/extension-0.5B.json.gz -- $P/environment/.venv/bin/python $P/scripts/run_extension.py 0.5B`
- 1.5B run: the same command with `extension-1.5B.json.gz` and `1.5B`.
- Analysis: `./environment/.venv/bin/python ./scripts/analyze_extension.py`
