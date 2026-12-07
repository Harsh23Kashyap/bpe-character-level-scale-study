"""Sign floor for the primary endpoint (AMENDMENT-1.md), written once.

python sign_floor.py  (reads results/extension/{0.5B,1.5B}/per_prompt.jsonl and results/extension/analysis.json)

PROTOCOL.md, Analysis plan: a direction counts only if at least 21 of 30 prompts share the sign of delta;
the sealed scripts/analyze_extension.py does not apply this rule, so it is applied here without changing
any sealed file or any number in analysis.json.
"""
import json
import math
import os

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXT = os.path.join(PKG, "results", "extension")
FLOOR = 21


def load(size):
    with open(os.path.join(EXT, size, "per_prompt.jsonl")) as f:
        return {r["arxiv_id"]: r for r in map(json.loads, f)}


def gap(rec):
    e = rec["encoders"]
    return math.log(e["character_level"]["per_token_ppl"]) - math.log(e["standard"]["per_token_ppl"])


def sign_test_p(k, n):
    """Exact two-sided binomial sign test, p = 0.5."""
    tail = sum(math.comb(n, j) for j in range(max(k, n - k), n + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def main():
    small, large = load("0.5B"), load("1.5B")
    ids = sorted(set(small) & set(large))
    delta = [gap(large[i]) - gap(small[i]) for i in ids]
    neg = sum(d < 0 for d in delta)
    pos = sum(d > 0 for d in delta)
    with open(os.path.join(EXT, "analysis.json")) as f:
        sealed = json.load(f)["primary"]["verdict"]
    if sealed == "shrinks":
        final = "shrinks" if neg >= FLOOR else "inconclusive (sign floor fails)"
    elif sealed == "grows":
        final = "grows" if pos >= FLOOR else "inconclusive (sign floor fails)"
    else:
        final = sealed
    out = {
        "n_prompts": len(ids), "delta_negative": neg, "delta_positive": pos, "delta_zero": len(ids) - neg - pos,
        "floor": FLOOR, "sign_test_p_two_sided": sign_test_p(max(neg, pos), neg + pos),
        "sealed_script_verdict": sealed, "protocol_verdict": final,
        "per_prompt_delta": dict(zip(ids, delta)),
    }
    out_dir = os.path.join(PKG, "results", "amendment-1")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "sign_floor.json"), "x") as f:
        json.dump(out, f, indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "per_prompt_delta"}, indent=1))


if __name__ == "__main__":
    main()
