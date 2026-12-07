# scripts

Run from the package folder with `environment/.venv/bin/python`. Model runs go through the toolkit's heavy queue; exact commands are in `PROTOCOL.md` (Unrun) and `results/rerun.json`.

- `fetch_prompts.py`: arXiv API queries (CC0 metadata) to `data/prompts.jsonl`, first five sentences per abstract.
- `run_baseline.py`: development-slice baseline (Table 3 distance columns and per-token perplexity at 0.5B), written once.
- `summarize.py <per_prompt.jsonl> <summary.json>`: Table 3 columns, primary endpoint and mechanism check for one file.
- `run_extension.py {0.5B,1.5B}`: sealed run for one model; refuses to start on a broken seal or an existing output folder.
- `analyze_extension.py`: sealed primary endpoint and mechanism check, written once.
- `sign_floor.py`: the sign floor added by `AMENDMENT-1.md`, written once into `results/amendment-1/`.
- `with_receipt.py <receipt.json.gz> -- <cmd>`: runs a command without AWS, GitHub or Hugging Face tokens and keeps a receipt.
- `rerun_clean.py run {0.5B,1.5B}` and `rerun_clean.py analyze`: clean rerun of the sealed scripts into `results/rerun/`.
