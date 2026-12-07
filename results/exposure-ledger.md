# Exposure ledger

What was looked at before the seal, so later readers can judge how far the design was fitted to data.

| When (2026-12-02) | Data | What was seen | Used for |
|---|---|---|---|
| 02:02 | `data/prompts.jsonl`, all 347 rows | Row counts per category and split only (dev 30, eval candidates 317) | Checking the fetch |
| 02:05 to 02:08 | Development slice, 30 prompts (order 0 to 4 per category) | Prompt text, all five encodings, distance metrics, Qwen2-0.5B-Instruct scores | Unit tests, baseline, design change, cohort size |
| 02:13 | Evaluation cohort, 30 prompts (eval rows, order 5 to 9 per category) | arXiv IDs, categories and splits only, in `tests/test_runners.py`; no text printed, no encoding or score computed | Checking the cohort rule |
| none | Qwen2-1.5B-Instruct | Not downloaded; only its tokenizer.json hash was checked (identical) and its file list read | Feasibility |

The remaining 287 evaluation candidates were never encoded or scored.
