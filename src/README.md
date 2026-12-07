# src

`bpe_study.py`: the encoders written from the paper (standard through Hugging Face tokenizers, left to right, maximal compression per Algorithm 1, merge shuffle with a fixed seed, character level), the Table 3 distance metrics and prompt scoring (total NLL, per-token perplexity, bits per byte). There is no official code; every encoder works per pretoken of the Qwen2 byte-level BPE tokenizer. Tests: `environment/.venv/bin/python -m pytest -q tests` from the package folder.
