"""Development-slice baseline: Table 3 distance columns and per-token perplexity, written once."""
import json
import os
import sys
import time

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))
import bpe_study as B  # noqa: E402

TOKENIZER = os.path.join(PKG, "private", "raw", "hf", "Qwen2-0.5B-Instruct.tokenizer.json")
MODEL_DIR = os.path.join(os.path.dirname(os.path.dirname(PKG)), "cache", "models", "Qwen",
                         "Qwen2-0.5B-Instruct@c540970f9e29518b1d8f06ab8b24cba66ad77b6d")
OUT = os.path.join(PKG, "results", "baseline")


def main():
    os.makedirs(OUT, exist_ok=False)
    with open(os.path.join(PKG, "data", "prompts.jsonl")) as f:
        rows = [r for r in map(json.loads, f) if r["split"] == "dev"]
    enc = B.Encoders(TOKENIZER, shuffle_seed=0)
    scorer = B.Scorer(MODEL_DIR, enc.start_id, threads=4)
    with open(os.path.join(OUT, "per_prompt.jsonl"), "x") as out:
        for k, row in enumerate(rows):
            t0 = time.time()
            text = row["prompt"]
            ids = enc.encode_all(text)
            n_bytes = len(enc.decode(ids["standard"]).encode("utf-8"))
            rec = {"arxiv_id": row["arxiv_id"], "category": row["category"], "n_bytes": n_bytes, "encoders": {}}
            for name, seq in ids.items():
                assert enc.decode(seq) == enc.decode(ids["standard"]), name
                nll = scorer.token_nll(seq)
                rec["encoders"][name] = {
                    "jaccard": B.jaccard_distance(seq, ids["standard"]),
                    "levenshtein": B.levenshtein(seq, ids["standard"]),
                    "edit": B.normalized_edit(seq, ids["standard"]),
                    **B.prompt_scores(nll, n_bytes),
                }
                if name == "character_level":
                    mask = enc.word_initial_mask(text)
                    initial = [x for x, m in zip(nll, mask) if m]
                    inner = [x for x, m in zip(nll, mask) if not m]
                    rec["encoders"][name]["mean_nll_word_initial"] = sum(initial) / len(initial)
                    rec["encoders"][name]["mean_nll_word_internal"] = sum(inner) / len(inner) if inner else None
            rec["seconds"] = round(time.time() - t0, 2)
            out.write(json.dumps(rec) + "\n")
            out.flush()
            print(k, row["arxiv_id"], rec["seconds"], flush=True)


if __name__ == "__main__":
    main()
