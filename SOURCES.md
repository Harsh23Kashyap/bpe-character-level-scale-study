# Sources

All accessed 2026-12-02. No source file was modified; local copies of the small files are kept in private/raw/.

## Paper
- Sawada, T. and Goyal, K. "Train It and Forget It: Merge Lists are Unnecessary for BPE Inference in Language Models." EMNLP 2025 main conference.
  - Published PDF: https://aclanthology.org/2025.emnlp-main.1775.pdf (DOI https://doi.org/10.18653/v1/2025.emnlp-main.1775), 14 pages, sha256 4cd4ebc7c174b136747fbb70384f4490f7e9772505e14afc336757ad32a68170. License: the ACL Anthology landing page says "Materials published in or after 2016 are licensed on a Creative Commons Attribution 4.0 International License." Used to check Tables 1 to 3 and the metric definitions against arXiv v1; it has the same page count (14), Figures 1 to 6 and Tables 1 to 6, but some prose differs (for example the Related Work wording).
  - arXiv: https://arxiv.org/abs/2508.06621v1 (8 Aug 2025), PDF sha256 a3d0379176c01ed1ccd8abfc3afd45cfb133d8be389f6393d4d15463dd0d6e12, LaTeX source bundle https://arxiv.org/e-print/2508.06621v1. License: CC BY 4.0 (linked from the abstract page). Used to read the text, tables, Algorithm 1 and the figure images; every number in Tables 1 to 3 matches the EMNLP PDF.
- Code: none released (no repository linked in either version).

## Model and tokenizer
- Qwen/Qwen2-0.5B-Instruct, https://huggingface.co/Qwen/Qwen2-0.5B-Instruct, revision c540970f9e29518b1d8f06ab8b24cba66ad77b6d, Apache License 2.0 (LICENSE file read). Planned scale substitute for the paper's model; tokenizer.json downloaded (sha256 f7c9b2dba4a296b1aa76c16a34b8225c0c118978400d4bb66bff0902d702f5b8). Weights not downloaded yet.
- Qwen/Qwen2-7B-Instruct, https://huggingface.co/Qwen/Qwen2-7B-Instruct, revision f2826a00ceef68f0f2b946d945ecc0477ce4450c, Apache License 2.0 (LICENSE file read). The paper's model. Only tokenizer.json was downloaded, to confirm it is byte-identical to the 0.5B one (same sha256). Weights not downloaded.

## Data
- ARC, allenai/ai2_arc, https://huggingface.co/datasets/allenai/ai2_arc, revision 210d026faf9955653af8916fad021475a3f00453, CC BY-SA 4.0 (dataset card license field). Planned for the secondary target; not downloaded.
- S2ORC prompts used by the paper (5,899 examples): not released. A public substitute will be chosen at design time.

## Authorship and affiliation checks
- OpenAlex work W4416035156, https://api.openalex.org/works/W4416035156 (OpenAlex data is CC0). Used for authors, affiliations and the EMNLP DOI of candidate 1.
- OpenAlex record for DOI 10.18653/v1/2024.acl-long.855, https://api.openalex.org/works/doi:10.18653/v1/2024.acl-long.855 (CC0). Used for authors and affiliations of candidate 2.
- arXiv API, https://export.arxiv.org/api/query?id_list=2508.06621,2311.08817. Used for titles, versions and comments.
- Kartik Goyal homepage, https://kartikgo.github.io/ (publication list and advising list). Used to build the shortlist and to confirm the first author's role.
- Georgia Tech profile pages, https://www.cc.gatech.edu/people/kartik-goyal and https://ic.gatech.edu/people/kartik-goyal. Used for title, school and affiliation.

## Added in the design stage (2026-12-02)
- arXiv API, https://export.arxiv.org/api/query, 6 queries (cs.CL, math.PR, astro-ph.GA, q-bio.NC, econ.EM, cond-mat.mtrl-sci; submitted 1 to 31 March 2024; 60 results each, sorted by submission date). Raw Atom XML in `data/raw/`, prompts in `data/prompts.jsonl`. License: arXiv descriptive metadata, abstracts included, is CC0 1.0 per https://info.arxiv.org/help/api/tou.html (read 2026-12-02). Used as the public substitute for the unreleased S2ORC prompts.
- Qwen/Qwen2-0.5B-Instruct weights, model.safetensors at revision c540970f9e29518b1d8f06ab8b24cba66ad77b6d, sha256 130282af0dfa9fe5840737cc49a0d339d06075f83c5a315c3372c9a0740d0b96, Apache 2.0. Kept in the shared cache, not the package. Used for the baseline perplexities.
- Qwen/Qwen2-1.5B-Instruct, https://huggingface.co/Qwen/Qwen2-1.5B-Instruct, revision 2ebb13f1f55edeb5bd4b108d0ad589397a6ee4ac, Apache 2.0 (model card license field). Only tokenizer.json was fetched, to confirm the same sha256 (f7c9b2db...); weights not downloaded. Planned second model size for the extension.
- Cao, K. and Rimell, L. "You should evaluate your language model on marginal likelihood over tokenisations." EMNLP 2021. Cited in the chosen paper's related work; named in IDEAS.md as the closest work met, not read.
