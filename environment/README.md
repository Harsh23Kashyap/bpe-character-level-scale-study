# Environment

Setup on a fresh macOS or Linux machine with uv installed:

```
cd environment
uv sync --python 3.11
.venv/bin/python -m pytest -q ../tests
```

`uv sync` installs exactly the versions in `uv.lock` (torch 2.15.0, transformers 5.24.1, tokenizers 0.23.3, numpy 2.4.6). No package needs credentials and nothing uses `trust_remote_code`.

Model weights are not stored in the package. Put each Hugging Face snapshot under `<root>/cache/models/Qwen/<name>@<revision>/` with `config.json`, `generation_config.json`, `tokenizer.json`, `tokenizer_config.json`, `LICENSE` and `model.safetensors`, downloaded from `https://huggingface.co/Qwen/<name>/resolve/<revision>/<file>`:
- Qwen2-0.5B-Instruct at c540970f9e29518b1d8f06ab8b24cba66ad77b6d
- Qwen2-1.5B-Instruct at 2ebb13f1f55edeb5bd4b108d0ad589397a6ee4ac

The runners check that tokenizer.json has sha256 f7c9b2dba4a296b1aa76c16a34b8225c0c118978400d4bb66bff0902d702f5b8. Runs set `HF_HUB_OFFLINE=1` and drop AWS, GitHub and Hugging Face tokens from the environment (`scripts/with_receipt.py`).
