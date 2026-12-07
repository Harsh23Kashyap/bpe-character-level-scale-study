# Feasibility

Checked 2026-12-02 on this laptop (Apple silicon, CPU only, 29 GB free disk at the start; shared cache at 11 GB of its 15 GB cap before the 1.5B download).

## Tools and install commands actually used
- uv 0.11.31, CPython 3.11.15 (`/opt/homebrew/bin/python3.11`).
- `cd environment && UV_CACHE_DIR=<root>/cache/uv uv lock --python /opt/homebrew/bin/python3.11` (62 packages resolved), then `uv sync --python /opt/homebrew/bin/python3.11` (4.7 s from the shared cache).
- Direct pins in `environment/pyproject.toml`: numpy 2.4.6, tokenizers 0.23.3, safetensors 0.8.0, torch 2.15.0, transformers 5.24.1, pytest (resolved in `environment/uv.lock`). Imported versions checked: torch 2.15.0, transformers 5.24.1, tokenizers 0.23.3, numpy 2.4.6.
- Lockfile: `environment/uv.lock`.

## Pinned inputs
| Input | Revision | sha256 | License |
|---|---|---|---|
| Qwen2-0.5B-Instruct model.safetensors (988,097,824 bytes, in `cache/models/Qwen/`) | c540970f9e29518b1d8f06ab8b24cba66ad77b6d | 130282af0dfa9fe5840737cc49a0d339d06075f83c5a315c3372c9a0740d0b96 | Apache 2.0 |
| Qwen2 tokenizer.json (0.5B, 1.5B and 7B Instruct) | as above; 1.5B at 2ebb13f1f55edeb5bd4b108d0ad589397a6ee4ac | f7c9b2dba4a296b1aa76c16a34b8225c0c118978400d4bb66bff0902d702f5b8 | Apache 2.0 |
| Qwen2-1.5B-Instruct model.safetensors (3,087,467,144 bytes per the Hub file list) | 2ebb13f1f55edeb5bd4b108d0ad589397a6ee4ac | not downloaded | Apache 2.0 (model card field) |
| `data/prompts.jsonl` (347 prompts from 6 arXiv API queries, raw Atom XML in `data/raw/`) | queries in `scripts/fetch_prompts.py`, March 2024 submissions | f532036402a1daf346d5baafa6fc1e8df9f9664036642e57b716829be2e4f977 | arXiv descriptive metadata, abstracts included, is CC0 1.0 per https://info.arxiv.org/help/api/tou.html |

## Preflight results
- Unit tests: 13 of 13 pass (`environment/.venv/bin/python -m pytest -q tests/`), including the hand-written merge encoder matching Hugging Face on 33 of 33 texts, round-trip decoding for all five encoders, and maximal compression matching brute force on 4 words.
- Baseline (development slice, 30 prompts, 0.5B): ran; 5.62 s per prompt for 5 encoders.
- Extension cost estimate (unmeasured): 3 encoders per prompt, so about 3 s per prompt at 0.5B and, assuming time grows with parameter count, about 9 s at 1.5B, about 6 minutes in all for 30 prompts at both sizes. The 1.5B weights fit the cache cap (11 GB plus 3.1 GB, under 15 GB).
- Not feasible here: the 7B model in a 15-minute CPU run, and the ARC, MMLU, WMT and MAUVE columns.
