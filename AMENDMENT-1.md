# Amendment 1: apply the sign floor to the primary verdict

Written 2026-12-02 at 02:21 (+0530), after the seal and after the 0.5B evaluation run started, before any evaluation score was read.

## What is missing
PROTOCOL.md, Analysis plan, says a direction counts only if at least 21 of 30 prompts share the sign of delta, and calls the result inconclusive when this sign floor fails. The sealed `scripts/analyze_extension.py` sets its verdict from the bootstrap interval alone and does not count signs.

## Correction
`scripts/sign_floor.py` (new, not sealed) reads the two sealed-run `per_prompt.jsonl` files, recomputes delta per prompt with the same formula as the sealed script, counts negative and positive deltas, gives the exact two-sided sign test p, and applies the floor to the sealed script's verdict:
- "shrinks" stands only if at least 21 of 30 deltas are negative;
- "grows" stands only if at least 21 of 30 deltas are positive;
- "tie" and "inconclusive" pass through unchanged.

Output goes to a new directory, `results/amendment-1/sign_floor.json`, opened in exclusive mode.

## What does not change
No sealed file is edited. The model runs, `results/extension/analysis.json`, the endpoint, the margin, the interval method and the mechanism rule stay as sealed. The reported primary result is the sealed script's median and interval with the verdict from `results/amendment-1/sign_floor.json`.

## Command
From the package folder, after `scripts/analyze_extension.py`: `environment/.venv/bin/python scripts/sign_floor.py`
