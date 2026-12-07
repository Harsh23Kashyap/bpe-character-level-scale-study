# Data and licenses

| Item | Where | Source | License | In this package |
|---|---|---|---|---|
| Prompts: first five sentences of March 2024 arXiv abstracts, 6 categories | `data/prompts.jsonl`, raw Atom XML in `data/raw/` | arXiv API, https://export.arxiv.org/api/query | arXiv metadata, abstracts included, is CC0 1.0 (https://info.arxiv.org/help/api/tou.html, read 2026-12-02) | yes |
| Qwen2-0.5B-Instruct, revision c540970f9e29518b1d8f06ab8b24cba66ad77b6d | shared model cache, outside the package | https://huggingface.co/Qwen/Qwen2-0.5B-Instruct | Apache License 2.0 (LICENSE file read) | no; model.safetensors sha256 130282af0dfa9fe5840737cc49a0d339d06075f83c5a315c3372c9a0740d0b96 |
| Qwen2-1.5B-Instruct, revision 2ebb13f1f55edeb5bd4b108d0ad589397a6ee4ac | shared model cache, outside the package | https://huggingface.co/Qwen/Qwen2-1.5B-Instruct | Apache License 2.0 (LICENSE file read) | no; model.safetensors sha256 302e327795994403cb1e3cb6a3345c76b246b894d14078c936b570c83a4e9057 |
| Qwen2 tokenizer.json, sha256 f7c9b2dba4a296b1aa76c16a34b8225c0c118978400d4bb66bff0902d702f5b8 | private copy for the tests | the 0.5B repository above | Apache License 2.0 | private only |
| The paper, arXiv 2508.06621v1 | read, not redistributed | https://arxiv.org/abs/2508.06621v1 | CC BY 4.0 | no; only numbers quoted from Table 3, with citation |
| Results under `results/`, the site data and QA records | `results/`, `website/`, `qa/` | produced here by the code in this package | MIT, as `LICENSE` | yes |

No personal data, no human participants and no scraped personal pages. The S2ORC prompts and the ARC dataset named in the paper were not downloaded.
