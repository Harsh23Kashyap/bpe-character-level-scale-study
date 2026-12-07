# Paper selection: Kartik Goyal, Georgia Tech

Checked 2026-12-02. Speed rule (1 Dec): shortlist at most 2 papers and take the first one that passes the feasibility gate.

## How the shortlist was made
Both candidates come from the publication list on https://kartikgo.github.io/. I picked 2 papers on decoding and tokenization in which at least one reported result needs only forward passes of a pretrained model, or no model at all. The gate asks for: authorship, access, artifact, data, compute fit and scale. Compute fit means a CPU-only Apple laptop, free tools and pip wheels, with the primary experiment taking under 30 minutes including its clean rerun, so about 15 minutes per run.

## Candidate 1: Train It and Forget It: Merge Lists are Unnecessary for BPE Inference in Language Models
- Venue and year: EMNLP 2025 main conference, DOI 10.18653/v1/2025.emnlp-main.1775; arXiv 2508.06621v1 (8 Aug 2025).
- Authors: Tomohiro Sawada (first author, Georgia Institute of Technology) and Kartik Goyal (last author, Georgia Institute of Technology). They are the only 2 authors. Affiliations are from page 1 of the arXiv PDF and from OpenAlex record W4416035156. The homepage "Advising" section lists Tomohiro Sawada as one of his Ph.D. students.
- Open access: https://aclanthology.org/2025.emnlp-main.1775.pdf and https://arxiv.org/abs/2508.06621. The arXiv abstract page links CC BY 4.0. Every number in Tables 1, 2 and 3 is the same in the arXiv LaTeX source and in the text extracted from the EMNLP PDF.
- Code: no official code is released. The arXiv v1 source and the EMNLP PDF link no repository; their only GitHub links point at encoder source lines in Hugging Face tokenizers, tiktoken, SentencePiece and fastBPE. The paper specifies every encoder: left-to-right greedy in Section 2.3, maximal compression as a dynamic program in Algorithm 1 (appendix), and truncation, random deletion, merge shuffle and character level in Section 3.2. Reimplementing them takes a short Python module on pip wheels (tokenizers, transformers, torch).
- Tokenizer and model: the paper uses Qwen-2-7B-Instruct. The tokenizer.json in Qwen/Qwen2-7B-Instruct (revision f2826a00ceef68f0f2b946d945ecc0477ce4450c) and the one in Qwen/Qwen2-0.5B-Instruct (revision c540970f9e29518b1d8f06ab8b24cba66ad77b6d) are byte-identical: sha256 f7c9b2dba4a296b1aa76c16a34b8225c0c118978400d4bb66bff0902d702f5b8, 151,643 BPE vocabulary entries, 151,387 merges and 3 added tokens. Each repository has an Apache License 2.0 LICENSE file (read). The weights are safetensors.
- Data and licenses: ARC (allenai/ai2_arc, revision 210d026faf9955653af8916fad021475a3f00453) is CC BY-SA 4.0 per its dataset card. I did not check the MMLU license. WMT15 De-En and WMT16 Cs-En are not checked because machine translation is out of scope here. The paper's 5,899 S2ORC prompts behind Table 3 are not released, so a rerun needs a public set of scientific text, with its license checked at design time.

### Feasibility gate
- Authorship: pass. He is the senior author and his Ph.D. student is the first author; both are at Georgia Tech.
- Access: pass. The PDF and the LaTeX source are open.
- Artifact: pass with reimplementation. There is no official code, but the paper specifies every encoder and the tokenizer and models are released under Apache 2.0.
- Data: pass for ARC, which is public. Partial for Table 3: the original prompts are not released, and a public substitute changes the absolute numbers but not the quantities measured.
- Compute fit: pass by estimate, not measured. The tokenizer-only metrics need no model: Jaccard, Levenshtein and normalized edit distance against the standard encoding (Table 3, Figures 3 to 6). The perplexity column and ARC accuracy need forward passes and no generation. For 300 prompts and 5 encoders, about 1,500 forward passes on Qwen2-0.5B-Instruct, a rough estimate is 10 minutes per run (unmeasured); if the first run takes over 15 minutes, cut to 150 prompts. Machine translation (COMET) and open-ended generation (MAUVE over 5,899 generations) need thousands of generations and are out of scope.
- Scale: pass for the tokenizer metrics, which depend only on the tokenizer and the prompts, and the 0.5B model has the same tokenizer byte for byte. Perplexity and ARC accuracy at 0.5B will differ from the 7B numbers. Whether the ordering of encoders holds at 0.5B is an open question and will be reported as one.

### Substance scores
- Scientific value, 21 of 30: the claim is clear and has a security motive (merge-list-free compression encoders keep performance and merge-list corruptions lose it). Tables 1 to 3 give single point estimates with no confidence intervals and no seed variation.
- Centrality, 22 of 25: a 2025 paper on tokenization inference, written by him as senior author with his Ph.D. student, close to his decoding and structured segmentation work.
- Headroom, 16 of 20: no released code and one model. Table 3 has a pattern the text does not explain: the character-level encoding is the most distant from the standard one (normalized edit distance 0.964) yet has the lowest prompt perplexity, 58.212 against 83.798 for the standard encoder. The text does not define how the Table 3 metrics are normalized.
- Scale invariance, 12 of 15: with the same tokenizer the distance metrics transfer exactly; perplexity and accuracy depend on the model.
- Application and fit, 8 of 10: pip wheels, a public model and public data, CPU forward passes only, and a small pretrained model on public text.
- Total: 79 of 100.

## Candidate 2: MAP's not dead yet: Uncovering true language model modes by conditioning away degeneracy
- Venue and year: ACL 2024 long paper, DOI 10.18653/v1/2024.acl-long.855; arXiv 2311.08817v2 (arXiv comment: "52 pages, 5 figures, ACL version"). The homepage notes "Outstanding paper SAC award."
- Authors: Davis Yoshida (Toyota Technological Institute at Chicago), Kartik Goyal (Georgia Institute of Technology) and Kevin Gimpel (Toyota Technological Institute at Chicago), per OpenAlex. He is the middle author of 3.
- Code and data licenses: not checked. The arXiv abstract gives no code link, and I searched no further.
- Feasibility gate: not run, because candidate 1 passed first and the speed rule stops at the first pass. The abstract describes exact search over machine translation models and language models plus examples from LLaMA-7B; the cost of exact search on this CPU is unknown.
- Substance scores: not scored, because the paper was not read.

## Chosen paper
Chosen paper: Train It and Forget It: Merge Lists are Unnecessary for BPE Inference in Language Models (Sawada and Goyal, EMNLP 2025).

Why it won: it was the first candidate to pass the gate. Its tokenizer-level result (Table 3 and Figures 3 to 6) can be rerun on this CPU with the identical tokenizer, and the parts that depend on the model need forward passes only.

Proposed reproduction target (proposed, unrun): the Table 3 rows for Standard, Left to right, Maximal Comp., Merge Shuffle and Character-level, meaning their Jaccard, Levenshtein, normalized edit distance and prompt perplexity, measured on a public set of scientific text, with Qwen2-0.5B-Instruct in place of Qwen-2-7B-Instruct for the perplexity column. ARC accuracy (Tables 1 and 2) is a secondary target if time allows.

Risks carried forward: there is no official code, so the encoders will be separately implemented; the paper's prompts are not released; and running at 0.5B instead of 7B changes every number that depends on the model.
