# Gap

## Demonstrated
Sawada and Goyal (EMNLP 2025) take Qwen-2-7B-Instruct, trained with merge-list BPE, and encode only the prompt with other BPE inference schemes. On ARC, MMLU, WMT and S2ORC open-ended generation (Tables 1 and 2), the two merge-list-free compression encoders (left to right, maximal compression) stay close to the standard encoder, and the targeted corruptions (merge shuffle, character level, random deletion, truncation) lose much more on translation and generation. Table 3 measures, on 5,899 S2ORC prompts, how far each encoding is from the standard one (Jaccard, Levenshtein, normalized edit) and the prompt perplexity. Every number is one run of one 7B model, with no interval. Assumption: the prompt is encoded per pretoken after the tokenizer's own pretokenizer.

## Reproducible here
- Exactly: the tokenizer (byte-identical tokenizer.json across Qwen2 0.5B, 1.5B and 7B Instruct, sha256 f7c9b2db...) and all five encoders, separately implemented; a hand-written merge-based encoder matches the Hugging Face encoder on 33 of 33 test texts.
- Approximately: the Table 3 distance columns on public text (first five sentences of 30 arXiv abstracts, CC0), because the S2ORC prompts are not released.
- At smaller scale only: prompt perplexity with Qwen2-0.5B-Instruct (run) and Qwen2-1.5B-Instruct (planned). The 7B model does not fit this CPU in a 15-minute run.
- Not here: ARC, MMLU, COMET and MAUVE (thousands of generations).

## Weakness
- Table 3 reports a character-level prompt perplexity of 58.212, below the standard encoder's 83.798, while the text reads higher perplexity as a sign of unconventional, undertrained tokens. The paper does not define the perplexity (model, normalization, conditioning) and does not discuss this row.
- On our development slice (30 prompts, Qwen2-0.5B-Instruct, per-token perplexity after one start token) the character-level mean per-token perplexity is 15,046.7 against 21.9 for standard; 30 of 30 prompts have character level above standard. So the reported ordering is not a property of the tokenizer or the text; it depends on the model, the scale or an unstated definition.
- No intervals or seeds anywhere; the merge-shuffle seed and semantics are not stated, and our seed-0 shuffle is closer to standard (Edit 0.857) than the paper's (0.959).

## Prior work
The paper does not vary model size. Cao and Rimell (2021), cited in its related work, argue that language models should be scored by marginal likelihood over tokenisations rather than one segmentation; that is the closest work met in the reading. No search for later work was done (quick depth).

## Outcomes
- Useful: a sealed two-scale comparison that says whether the character-level perplexity gap shrinks from 0.5B to 1.5B by more than 0.25 nats, with the mechanism check pointing the same way.
- Tie: the change in the gap sits inside plus or minus 0.25 nats, which says scale up to 1.5B does not move the ordering toward Table 3.
- Failure: the 1.5B run does not finish in the time box, or the encoders stop decoding to the same text; both are reported, not hidden.
