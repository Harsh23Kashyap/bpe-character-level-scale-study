"""Sealed extension run for one model: python run_extension.py {0.5B,1.5B}

Refuses to start if the seal is missing or broken, and refuses to write into an existing run directory.
"""
import hashlib
import json
import os
import sys
import time

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(PKG))
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, os.path.join(ROOT, "toolkit"))
import bpe_study as B  # noqa: E402
from prt import integrity  # noqa: E402

TOKENIZER_SHA256 = "f7c9b2dba4a296b1aa76c16a34b8225c0c118978400d4bb66bff0902d702f5b8"
MODELS = {
    "0.5B": "Qwen2-0.5B-Instruct@c540970f9e29518b1d8f06ab8b24cba66ad77b6d",
    "1.5B": "Qwen2-1.5B-Instruct@2ebb13f1f55edeb5bd4b108d0ad589397a6ee4ac",
}
ENCODERS = ["standard", "character_level", "left_to_right"]
EVAL_ORDERS = range(5, 10)


def cohort(pkg):
    with open(os.path.join(pkg, "data", "prompts.jsonl")) as f:
        return [r for r in map(json.loads, f) if r["split"] == "eval" and r["order"] in EVAL_ORDERS]


def preflight(pkg, size):
    if not os.path.exists(os.path.join(pkg, "results", "freeze.json")):
        sys.exit("no seal: results/freeze.json is missing")
    broken = integrity.check_seal(pkg)
    if broken:
        sys.exit(f"seal broken: {broken}")
    out_dir = os.path.join(pkg, "results", "extension", size)
    if os.path.exists(out_dir):
        sys.exit(f"refusing to overwrite {out_dir}")
    return out_dir


def main(size):
    out_dir = preflight(PKG, size)
    model_dir = os.path.join(ROOT, "cache", "models", "Qwen", MODELS[size])
    tok_path = os.path.join(model_dir, "tokenizer.json")
    with open(tok_path, "rb") as f:
        if hashlib.sha256(f.read()).hexdigest() != TOKENIZER_SHA256:
            sys.exit("tokenizer.json differs from the sealed tokenizer")
    rows = cohort(PKG)
    os.makedirs(out_dir)
    enc = B.Encoders(tok_path)
    scorer = B.Scorer(model_dir, enc.start_id, threads=4)
    progress = os.path.join(out_dir, "progress.jsonl")
    with integrity.open_new(os.path.join(out_dir, "per_prompt.jsonl")) as out:
        for k, row in enumerate(rows):
            t0 = time.time()
            text = row["prompt"]
            ids = {name: getattr(enc, name)(text) for name in ENCODERS}
            target = enc.decode(ids["standard"])
            n_bytes = len(target.encode("utf-8"))
            rec = {"arxiv_id": row["arxiv_id"], "category": row["category"], "n_bytes": n_bytes, "encoders": {}}
            for name, seq in ids.items():
                if enc.decode(seq) != target:
                    raise RuntimeError(f"{name} does not decode to the prompt for {row['arxiv_id']}")
                nll = scorer.token_nll(seq)
                rec["encoders"][name] = B.prompt_scores(nll, n_bytes)
                if name == "character_level":
                    mask = enc.word_initial_mask(text)
                    initial = [x for x, m in zip(nll, mask) if m]
                    inner = [x for x, m in zip(nll, mask) if not m]
                    rec["encoders"][name]["mean_nll_word_initial"] = sum(initial) / len(initial)
                    rec["encoders"][name]["mean_nll_word_internal"] = sum(inner) / len(inner)
            rec["seconds"] = round(time.time() - t0, 2)
            out.write(json.dumps(rec) + "\n")
            out.flush()
            integrity.append_progress(progress, {"k": k, "arxiv_id": row["arxiv_id"], "seconds": rec["seconds"]})


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in MODELS:
        sys.exit("usage: run_extension.py {0.5B,1.5B}")
    main(sys.argv[1])
