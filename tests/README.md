# tests

`environment/.venv/bin/python -m pytest -q tests` from the package folder (13 tests at the last run).

- `test_bpe_study.py` (7 tests): the hand-written merge encoder against Hugging Face on 3 sample texts and the 30 development prompts, every encoder decoding back to the input, the paper's "quantize" example, minimality of maximal compression, the character-level mask, known metric values and prompt-score identity. It reads the Qwen2 tokenizer from `private/raw/hf/Qwen2-0.5B-Instruct.tokenizer.json` (sha256 f7c9b2dba4a296b1aa76c16a34b8225c0c118978400d4bb66bff0902d702f5b8), which the public release leaves out; download `tokenizer.json` from the model repository at the revision in `environment/README.md` and put it at that path.
- `test_runners.py` (6 tests): the run preflight refuses a missing seal, a broken seal and an existing output folder and passes on an intact seal; the evaluation cohort is 30 prompts disjoint from the development prompts; the analysis runs on synthetic inputs and refuses to overwrite.
