"""Primary endpoint and mechanism check from the two sealed runs, written once.

python analyze_extension.py  (reads results/extension/{0.5B,1.5B}/per_prompt.jsonl)
"""
import json
import math
import os
import random
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MARGIN = 0.25
BOOT = 10000


def load(size):
    with open(os.path.join(PKG, "results", "extension", size, "per_prompt.jsonl")) as f:
        return {r["arxiv_id"]: r for r in map(json.loads, f)}


def median(xs):
    s = sorted(xs)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


def boot_ci(xs, seed=0):
    rng = random.Random(seed)
    vals = sorted(median([rng.choice(xs) for _ in xs]) for _ in range(BOOT))
    return [vals[int(0.025 * BOOT)], vals[int(0.975 * BOOT) - 1]]


def gap(rec, enc):
    e = rec["encoders"]
    return math.log(e[enc]["per_token_ppl"]) - math.log(e["standard"]["per_token_ppl"])


def verdict(ci):
    if ci[1] < -MARGIN:
        return "shrinks"
    if ci[0] > MARGIN:
        return "grows"
    if -MARGIN < ci[0] and ci[1] < MARGIN:
        return "tie"
    return "inconclusive"


def main():
    small, large = load("0.5B"), load("1.5B")
    ids = sorted(set(small) & set(large))
    if len(ids) != len(small) or len(ids) != len(large):
        sys.exit("the two runs do not cover the same prompts")
    delta = [gap(large[i], "character_level") - gap(small[i], "character_level") for i in ids]
    ctrl = [gap(large[i], "left_to_right") - gap(small[i], "left_to_right") for i in ids]

    def drop(key):
        return [small[i]["encoders"]["character_level"][key] - large[i]["encoders"]["character_level"][key] for i in ids]

    mech = [a - b for a, b in zip(drop("mean_nll_word_internal"), drop("mean_nll_word_initial"))]
    ci = boot_ci(delta)
    summary = {
        "n_prompts": len(ids),
        "primary": {"endpoint": "median over prompts of [gap at 1.5B minus gap at 0.5B], gap = log per-token "
                                "perplexity of character level minus standard", "median": median(delta),
                    "ci95_bootstrap": ci, "margin": MARGIN, "verdict": verdict(ci)},
        "gap_char_0.5B_median": median([gap(small[i], "character_level") for i in ids]),
        "gap_char_1.5B_median": median([gap(large[i], "character_level") for i in ids]),
        "share_gap_below_zero_1.5B": sum(gap(large[i], "character_level") < 0 for i in ids) / len(ids),
        "control_left_to_right_delta": {"median": median(ctrl), "ci95_bootstrap": boot_ci(ctrl)},
        "mechanism_internal_minus_initial_drop": {"median": median(mech), "ci95_bootstrap": boot_ci(mech),
                                                  "share_positive": sum(x > 0 for x in mech) / len(ids)},
    }
    with open(os.path.join(PKG, "results", "extension", "analysis.json"), "x") as f:
        json.dump(summary, f, indent=1)
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
