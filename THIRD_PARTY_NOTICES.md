# Third-party notices

## Design method
- unslop by Damir Sokolovsky (https://github.com/heydamir/unslop, commit 620163eedb3529d9cd23a3994ed8d287d06f760d), licensed CC BY 4.0. Its SKILL.md and references/signs.md guided the website's design review (website/UI-SPEC.md, website/UNSLOP_REVIEW.md). No unslop text or code is copied into this package; the review lists the signs checked in our own words.

## Build tools for the website (not part of the published pages except where noted)
- Vite 7.3.8, MIT License. The built JavaScript contains Vite's small module-loading helper.
- TypeScript 5.9.3, Apache License 2.0. Used for type checking only.
- esbuild 0.28.2, MIT License. Installed as a Vite dependency.

## Python dependencies (installed from `environment/uv.lock`, not copied into the package)
- torch 2.15.0: Apache-2.0 AND Apache-2.0 WITH LLVM-exception AND BSD-2-Clause AND BSD-3-Clause AND BSL-1.0 AND ISC AND MIT AND Zlib (package metadata).
- transformers 5.24.1: Apache License 2.0.
- tokenizers 0.23.3, safetensors 0.8.0, huggingface-hub 2.5.0: Apache License 2.0.
- numpy 2.4.6: BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 (package metadata).
- pytest 9.2.0: MIT License.

## Models and data
- Qwen2-0.5B-Instruct and Qwen2-1.5B-Instruct by the Qwen team, Apache License 2.0. Weights are downloaded at run time and not redistributed.
- arXiv abstracts and metadata, CC0 1.0.
- Sawada and Goyal, "Train It and Forget It: Merge Lists are Unnecessary for BPE Inference in Language Models", EMNLP 2025, CC BY 4.0. Numbers quoted from its Table 3 are cited where they appear. No code from the paper exists or was used; the encoders in `src/bpe_study.py` were written from its text.
