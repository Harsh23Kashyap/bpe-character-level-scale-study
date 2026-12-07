"""Summarize a per_prompt.jsonl file: Table 3 columns, the primary endpoint and the mechanism check.

python summarize.py <per_prompt.jsonl> <summary.json>
"""
import json
import math
import random
import sys

ENCODERS = ["standard", "left_to_right", "maximal_compression", "merge_shuffle", "character_level"]
COLUMNS = ["jaccard", "levenshtein", "edit", "per_token_ppl", "bits_per_byte", "n_tokens"]
BOOT = 10000
MARGIN = 0.05


def median(xs):
    s = sorted(xs)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


def boot_ci(xs, stat, seed=0):
    rng = random.Random(seed)
    vals = sorted(stat([rng.choice(xs) for _ in xs]) for _ in range(BOOT))
    return vals[int(0.025 * BOOT)], vals[int(0.975 * BOOT) - 1]


def sd(xs):
    m = sum(xs) / len(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))


def paired(rows, a, b, key, transform=lambda v: v):
    return [transform(r["encoders"][a][key]) - transform(r["encoders"][b][key]) for r in rows]


def main(path, out_path):
    with open(path) as f:
        rows = [json.loads(line) for line in f]
    n = len(rows)
    table = {e: {c: sum(r["encoders"][e][c] for r in rows) / n for c in COLUMNS} for e in ENCODERS}
    d = paired(rows, "character_level", "standard", "bits_per_byte")
    lo, hi = boot_ci(d, median)
    if lo > MARGIN:
        verdict = "supported: character level costs more bits per byte than standard"
    elif hi < -MARGIN:
        verdict = "refuted: character level costs fewer bits per byte than standard"
    elif -MARGIN < lo and hi < MARGIN:
        verdict = "tie within the equivalence margin"
    else:
        verdict = "inconclusive"
    ppl_flip = paired(rows, "character_level", "standard", "per_token_ppl", math.log)
    ctrl_ppl = paired(rows, "left_to_right", "standard", "per_token_ppl", math.log)
    ctrl_bpb = paired(rows, "left_to_right", "standard", "bits_per_byte")
    mech = [r["encoders"]["character_level"]["mean_nll_word_internal"]
            - r["encoders"]["character_level"]["mean_nll_word_initial"] for r in rows]
    summary = {
        "n_prompts": n,
        "table3_means": table,
        "primary": {"endpoint": "median over prompts of bits per byte, character level minus standard",
                    "median": median(d), "ci95_bootstrap": [lo, hi], "mean": sum(d) / n, "sd": sd(d),
                    "share_positive": sum(x > 0 for x in d) / n, "margin": MARGIN, "verdict": verdict},
        "per_token_log_ppl_char_minus_standard": {"median": median(ppl_flip),
                                                  "share_negative": sum(x < 0 for x in ppl_flip) / n},
        "token_ratio_char_over_standard": {"median": median([r["encoders"]["character_level"]["n_tokens"]
                                                             / r["encoders"]["standard"]["n_tokens"] for r in rows])},
        "control_left_to_right_minus_standard": {
            "log_ppl_median": median(ctrl_ppl), "bpb_median": median(ctrl_bpb),
            "same_sign_share": sum((a > 0) == (b > 0) for a, b in zip(ctrl_ppl, ctrl_bpb)) / n},
        "mechanism_internal_minus_initial_nll": {"median": median(mech),
                                                 "share_negative": sum(x < 0 for x in mech) / n},
    }
    with open(out_path, "x") as f:
        json.dump(summary, f, indent=1)
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
