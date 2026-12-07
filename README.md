# Character-level BPE prompts at two Qwen2 sizes

An independent study of Sawada and Goyal, "Train It and Forget It: Merge Lists are Unnecessary for BPE Inference in Language Models" (EMNLP 2025, arXiv 2508.06621v1). It reimplements the paper's merge-list-free encoders, checks its Table 3 prompt metrics at a smaller scale, and asks one sealed question about model size.

## Question
Table 3 of the paper reports a lower prompt perplexity for character-level encoding than for standard encoding with Qwen2-7B-Instruct. With Qwen2-0.5B-Instruct on 30 development prompts the order is reversed: the mean is 15,046.68 for character level against 21.93 for standard. The sealed question: does the character-level gap shrink by more than 0.25 nats per token from Qwen2-0.5B-Instruct to Qwen2-1.5B-Instruct? Both models use a tokenizer file that is byte-identical to the 7B model's.

## Finding
- The gap grows. For each prompt, g is the log per-token perplexity of the character-level encoding minus that of the standard encoding. Over 30 of 30 evaluation prompts the median change in g from 0.5B to 1.5B is +0.622 nats (95% bootstrap interval 0.471 to 0.732), and 26 of 30 changes are positive. The target is missed and the hypothesis is not supported.
- Control: left to right encoding, with about the same token count as standard (163.6 against 163.9 tokens on the 30 development prompts), changes by a median of +0.008 nats (95% interval -0.024 to 0.023), inside the 0.25 nat margin.
- The proposed mechanism is not supported: word-internal characters gained less from the larger model than word-initial ones (median -0.556 nats, 95% interval -0.705 to -0.436, positive for 3 of 30 prompts).

## What was reproduced, extended and built
- Reproduced: Table 3 distance columns on 30 development prompts with Qwen2-0.5B-Instruct. 7 of 8 value checks fell within tolerance and 3 of 3 orderings held; Merge Shuffle Edit was 0.857 against the paper's 0.959.
- Extended and measured: the character-level gap at 0.5B and 1.5B on 30 separate evaluation prompts, with the left to right control and a word-position mechanism check.
- Built: a static site with a prompt explorer. You pick any of the 30 evaluation prompts, see its saved numbers at both sizes, compare character level or left to right against standard and export the record as JSON.

## Install and run
From this folder. Model weights are not included; `environment/README.md` gives the repositories, revisions and sha256 values.

```
cd environment && uv sync --python 3.11 && cd ..
environment/.venv/bin/python -m pytest -q tests
python3 validate/validate_extension.py --out "$(mktemp -d)/validation.json"
```

- The sealed runs and the clean rerun need the two model snapshots and a few minutes of CPU each. Their exact commands are in `PROTOCOL.md` (Unrun) and `results/rerun.json`; `scripts/rerun_clean.py` writes only under `results/rerun/`.
- Site: `cd website && npm ci && npm run build && npm run check`, then `npm run preview` (binds 127.0.0.1). `SITE_BASE` sets the base path at build time.

## Evidence labels
Every claim in `CLAIMS.md` and `claims.json` carries one label: `actual local execution`, `locally frozen`, `separately implemented local validation`, `clean rerun` or `unrun`. The primary result has a separately written validator (37 of 37 checks, 9 of 9 planted corruptions rejected) and a clean rerun (180 of 180 total NLL values identical).

## Limits
- Two model sizes, 0.5B and 1.5B. The paper's number is at 7B, which was not run, so these results say nothing about the ordering at 7B.
- The paper does not define its perplexity. Here it is exp(total NLL / tokens) after one `<|endoftext|>` start token, float32 on CPU.
- The paper's S2ORC prompts are not released. These prompts are the first five sentences of March 2024 arXiv abstracts, 5 per category across 6 categories.
- The difference from Table 3 is one of setup: model size, prompts and the perplexity definition.
- n = 30 per analysis. Per-category medians and bits per byte medians are unrun.

## Licenses and credits
- Our code: MIT (`LICENSE`). Data, models and tools: `DATA_AND_LICENSES.md` and `THIRD_PARTY_NOTICES.md`.
- The paper is CC BY 4.0 (arXiv). arXiv metadata, abstracts included, is CC0 1.0. Qwen2-0.5B-Instruct and Qwen2-1.5B-Instruct are Apache License 2.0.

Built by Harsh Kashyap. An independent study of "Train It and Forget It: Merge Lists are Unnecessary for BPE Inference in Language Models"; not affiliated with or endorsed by its authors.

## Running the scripts from this repository

The scripts import one helper module, prt.integrity (file hashes and run receipts), which is included in vendor/prt/. Run them from the repository root with PYTHONPATH=vendor, for example `PYTHONPATH=vendor python3 -B scripts/<script>.py`. Where a command above sets PYTHONPATH=../../toolkit, use PYTHONPATH=vendor instead.
