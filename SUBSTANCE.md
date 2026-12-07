# Substance

## What an expert learns
With the tokenizer file the paper's 7B model uses, character-level prompts cost far more per token than standard prompts at 0.5B and 1.5B, and the gap widens with size (median +0.622 nats, 26 of 30 prompts), so the lower character-level perplexity in Table 3 needs a different perplexity definition or prompt set, or a reversal between 1.5B and 7B.

## Strongest objection
Two model sizes cannot establish a trend up to 7B, and the paper does not define its perplexity, so the 0.5B and 1.5B numbers may measure a different quantity from Table 3. Scoring the same 30 prompts with Qwen2-7B-Instruct under this definition would answer it directly. That run was not done because the 7B model does not fit a 15-minute run on this CPU.

## Auditor verdict
Accept, not thin. The sealed extension question has a clear negative answer with denominators (the gap grows, +0.622 nats, 26 of 30 prompts), a control inside its margin (+0.008 nats), a mechanism check that failed and is reported, a separate validator (37 of 37 checks, 9 of 9 planted corruptions rejected) and an exact clean rerun (180 of 180 values). The objection above stands and is stated on the site and in the email: nothing here tests Table 3 at 7B.
