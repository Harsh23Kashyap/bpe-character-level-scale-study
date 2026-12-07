"""Separately implemented validation of the extension results (standard library only, no producer imports).

python3 validate/validate_extension.py [--out results/extension-validation.json]

Recomputes every per-prompt metric from total NLL, token counts and bytes, the primary endpoint, the control,
the mechanism check, the sign floor and every reported count, then plants corruptions and requires each to fail.
Definitions come from PROTOCOL.md: per-token perplexity exp(total NLL / tokens), bits per byte
total NLL / (ln 2 x bytes), g = log PPL(character level) minus log PPL(standard), delta = g(1.5B) minus g(0.5B).
"""
import copy
import hashlib
import json
import math
import os
import random
import re
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIZES = ("0.5B", "1.5B")
ENCODERS = ("standard", "character_level", "left_to_right")
MARGIN, FLOOR, BOOT, N_COHORT = 0.25, 21, 10000, 30
CI_TOL = 0.03  # independent bootstrap draws differ from the producer's by Monte Carlo error only


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def jsonl(path):
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def load_inputs(ext_root):
    """ext_root holds <size>/per_prompt.jsonl, <size>/progress.jsonl and analysis.json."""
    return {
        "prompts": jsonl(os.path.join(PKG, "data", "prompts.jsonl")),
        "runs": {s: jsonl(os.path.join(ext_root, s, "per_prompt.jsonl")) for s in SIZES},
        "progress": {s: jsonl(os.path.join(ext_root, s, "progress.jsonl")) for s in SIZES},
    }


def median(xs):
    s = sorted(xs)
    n = len(s)
    return s[n // 2] if n % 2 else 0.5 * (s[n // 2 - 1] + s[n // 2])


def percentile(sorted_xs, q):
    pos = (len(sorted_xs) - 1) * q
    lo = int(math.floor(pos))
    hi = min(lo + 1, len(sorted_xs) - 1)
    return sorted_xs[lo] + (sorted_xs[hi] - sorted_xs[lo]) * (pos - lo)


def bootstrap_ci(xs, seed=0):
    rng = random.Random(seed)
    n = len(xs)
    meds = sorted(median([xs[rng.randrange(n)] for _ in range(n)]) for _ in range(BOOT))
    return [percentile(meds, 0.025), percentile(meds, 0.975)]


def interval_verdict(ci):
    if ci[1] < -MARGIN:
        return "shrinks"
    if ci[0] > MARGIN:
        return "grows"
    if ci[0] > -MARGIN and ci[1] < MARGIN:
        return "tie"
    return "inconclusive"


def sign_p(k, n):
    """Exact two-sided sign test for k of n in the larger direction."""
    return min(1.0, 2 * sum(math.comb(n, j) for j in range(k, n + 1)) / 2 ** n) if n else 1.0


def log_ppl(enc):
    return enc["total_nats"] / enc["n_tokens"]


def rel_close(a, b, tol):
    return abs(a - b) <= tol * max(abs(a), abs(b), 1e-300)


def implied_initial_count(enc):
    """total = a*c + b*(n - c) for word-initial mean a and word-internal mean b, so c is a whole number."""
    n, a, b = enc["n_tokens"], enc["mean_nll_word_initial"], enc["mean_nll_word_internal"]
    return n * (b - enc["total_nats"] / n) / (b - a)


def recompute(runs):
    small = {r["arxiv_id"]: r for r in runs["0.5B"]}
    large = {r["arxiv_id"]: r for r in runs["1.5B"]}
    ids = sorted(small)
    g = {s: {i: log_ppl(m[i]["encoders"]["character_level"]) - log_ppl(m[i]["encoders"]["standard"]) for i in ids}
         for s, m in (("0.5B", small), ("1.5B", large))}
    g_ltr = {s: {i: log_ppl(m[i]["encoders"]["left_to_right"]) - log_ppl(m[i]["encoders"]["standard"]) for i in ids}
             for s, m in (("0.5B", small), ("1.5B", large))}
    delta = {i: g["1.5B"][i] - g["0.5B"][i] for i in ids}
    ctrl = [g_ltr["1.5B"][i] - g_ltr["0.5B"][i] for i in ids]

    def drop(i, key):
        return small[i]["encoders"]["character_level"][key] - large[i]["encoders"]["character_level"][key]

    mech = [drop(i, "mean_nll_word_internal") - drop(i, "mean_nll_word_initial") for i in ids]
    d = [delta[i] for i in ids]
    ci = bootstrap_ci(d)
    neg, pos = sum(x < 0 for x in d), sum(x > 0 for x in d)
    first = interval_verdict(ci)
    if first == "grows":
        final = "grows" if pos >= FLOOR else "inconclusive (sign floor fails)"
    elif first == "shrinks":
        final = "shrinks" if neg >= FLOOR else "inconclusive (sign floor fails)"
    else:
        final = first
    mech_ci = bootstrap_ci(mech)
    return {
        "n_prompts": len(ids), "per_prompt_delta": delta,
        "primary_endpoint": median(d), "primary_ci95": ci, "interval_verdict": first, "protocol_verdict": final,
        "delta_negative": neg, "delta_positive": pos, "delta_zero": len(d) - neg - pos,
        "sign_test_p_two_sided": sign_p(max(neg, pos), neg + pos),
        "gap_char_0.5B_median": median(list(g["0.5B"].values())),
        "gap_char_1.5B_median": median(list(g["1.5B"].values())),
        "share_gap_below_zero_1.5B": sum(x < 0 for x in g["1.5B"].values()) / len(ids),
        "control_median": median(ctrl), "control_ci95": bootstrap_ci(ctrl),
        "mechanism_median": median(mech), "mechanism_ci95": mech_ci,
        "mechanism_share_positive": sum(x > 0 for x in mech) / len(ids),
        "mechanism_verdict": "supported" if median(mech) > 0 and mech_ci[0] > 0 else "not supported",
    }


def run_checks(data, analysis, floor_rec, protocol_hash):
    checks = []

    def check(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    prompts = data["prompts"]
    by_id = {r["arxiv_id"]: r for r in prompts}
    check("prompt ids unique in data/prompts.jsonl", len(by_id) == len(prompts), f"{len(by_id)} ids, {len(prompts)} rows")
    cohort = [r for r in prompts if r["split"] == "eval" and 5 <= r["order"] <= 9]
    dev = {r["arxiv_id"] for r in prompts if r["split"] == "dev"}
    cats = {}
    for r in cohort:
        cats[r["category"]] = cats.get(r["category"], 0) + 1
    check("cohort rule gives 30 prompts, 5 in each of 6 categories",
          len(cohort) == N_COHORT and len(cats) == 6 and set(cats.values()) == {5}, json.dumps(cats, sort_keys=True))
    check("cohort disjoint from the development slice", not dev & {r["arxiv_id"] for r in cohort},
          f"{len(dev)} dev ids")
    cohort_ids = [r["arxiv_id"] for r in cohort]

    for s in SIZES:
        rows, prog = data["runs"][s], data["progress"][s]
        ids = [r["arxiv_id"] for r in rows]
        check(f"{s}: rows equal the cohort, same order as data/prompts.jsonl", ids == cohort_ids,
              f"{len(ids)} rows, {len(set(ids))} unique")
        check(f"{s}: progress.jsonl k and ids match per_prompt.jsonl row order",
              [p["k"] for p in prog] == list(range(len(rows))) and [p["arxiv_id"] for p in prog] == ids,
              f"{len(prog)} progress lines")
        bad_cat = [r["arxiv_id"] for r in rows if by_id.get(r["arxiv_id"], {}).get("category") != r["category"]]
        check(f"{s}: category labels match data/prompts.jsonl", not bad_cat, f"mismatched: {bad_cat}")
        bad_bytes = [r["arxiv_id"] for r in rows
                     if r["arxiv_id"] in by_id and r["n_bytes"] != len(by_id[r["arxiv_id"]]["prompt"].encode("utf-8"))]
        check(f"{s}: n_bytes equals the UTF-8 length of the prompt", not bad_bytes, f"mismatched: {bad_bytes}")
        bad_id = []
        for r in rows:
            for e in ENCODERS:
                enc = r["encoders"][e]
                ok = (enc["n_tokens"] > 0 and math.isfinite(enc["total_nats"]) and enc["total_nats"] > 0
                      and rel_close(enc["per_token_ppl"], math.exp(enc["total_nats"] / enc["n_tokens"]), 1e-9)
                      and rel_close(enc["bits_per_byte"], enc["total_nats"] / (math.log(2) * r["n_bytes"]), 1e-9))
                if not ok:
                    bad_id.append(f"{r['arxiv_id']}/{e}")
        check(f"{s}: per-token perplexity and bits per byte recompute from total NLL, tokens and bytes", not bad_id,
              f"failing: {bad_id[:5]} of {len(rows) * 3}")
        bad_char = [r["arxiv_id"] for r in rows if r["encoders"]["character_level"]["n_tokens"] != r["n_bytes"]]
        check(f"{s}: character level has one token per byte", not bad_char, f"mismatched: {bad_char}")
        frac = [abs(implied_initial_count(r["encoders"]["character_level"]) -
                    round(implied_initial_count(r["encoders"]["character_level"]))) for r in rows]
        check(f"{s}: word-initial and word-internal means are consistent with total NLL (whole implied count)",
              max(frac) < 1e-4, f"max distance from a whole number {max(frac):.2e}")

    small = {r["arxiv_id"]: r for r in data["runs"]["0.5B"]}
    large = {r["arxiv_id"]: r for r in data["runs"]["1.5B"]}
    same = set(small) == set(large)
    check("both sizes cover the same prompts", same, f"{len(small)} and {len(large)}")
    if not same:
        return checks, None
    tok_diff = [f"{i}/{e}" for i in small for e in ENCODERS
                if small[i]["encoders"][e]["n_tokens"] != large[i]["encoders"][e]["n_tokens"]]
    tok_diff += [i for i in small if small[i]["n_bytes"] != large[i]["n_bytes"]]
    check("token counts and bytes identical across sizes (shared tokenizer)", not tok_diff, f"differing: {tok_diff[:5]}")
    cnt_diff = [i for i in small if round(implied_initial_count(small[i]["encoders"]["character_level"])) !=
                round(implied_initial_count(large[i]["encoders"]["character_level"]))]
    check("implied word-initial count identical across sizes", not cnt_diff, f"differing: {cnt_diff[:5]}")

    rec = recompute(data["runs"])
    p = analysis["primary"]
    check("primary median equals analysis.json", rel_close(rec["primary_endpoint"], p["median"], 1e-9),
          f"recomputed {rec['primary_endpoint']:.6f}, reported {p['median']:.6f}")
    check("primary bootstrap interval within tolerance",
          all(abs(a - b) <= CI_TOL for a, b in zip(rec["primary_ci95"], p["ci95_bootstrap"])),
          f"recomputed {[round(x, 4) for x in rec['primary_ci95']]}, reported "
          f"{[round(x, 4) for x in p['ci95_bootstrap']]}, tolerance {CI_TOL}")
    check("interval verdict equals analysis.json", rec["interval_verdict"] == p["verdict"] and p["margin"] == MARGIN,
          f"recomputed {rec['interval_verdict']}, reported {p['verdict']}")
    check("n_prompts reported 30", analysis["n_prompts"] == N_COHORT == rec["n_prompts"] == floor_rec["n_prompts"])
    for key, rk in (("gap_char_0.5B_median", "gap_char_0.5B_median"), ("gap_char_1.5B_median", "gap_char_1.5B_median"),
                    ("share_gap_below_zero_1.5B", "share_gap_below_zero_1.5B")):
        check(f"{key} equals analysis.json", rel_close(rec[rk], analysis[key], 1e-9) or rec[rk] == analysis[key] == 0,
              f"recomputed {rec[rk]}, reported {analysis[key]}")
    c = analysis["control_left_to_right_delta"]
    check("control median equals analysis.json", rel_close(rec["control_median"], c["median"], 1e-9),
          f"recomputed {rec['control_median']:.6f}, reported {c['median']:.6f}")
    check("control interval within tolerance",
          all(abs(a - b) <= CI_TOL for a, b in zip(rec["control_ci95"], c["ci95_bootstrap"])),
          f"recomputed {[round(x, 4) for x in rec['control_ci95']]}")
    m = analysis["mechanism_internal_minus_initial_drop"]
    check("mechanism median and share positive equal analysis.json",
          rel_close(rec["mechanism_median"], m["median"], 1e-9) and rec["mechanism_share_positive"] == m["share_positive"],
          f"recomputed {rec['mechanism_median']:.6f} and {rec['mechanism_share_positive']}")
    check("mechanism interval within tolerance",
          all(abs(a - b) <= CI_TOL for a, b in zip(rec["mechanism_ci95"], m["ci95_bootstrap"])),
          f"recomputed {[round(x, 4) for x in rec['mechanism_ci95']]}")
    mech_rep = "supported" if m["median"] > 0 and m["ci95_bootstrap"][0] > 0 else "not supported"
    check("mechanism verdict from reported numbers equals recomputed verdict", mech_rep == rec["mechanism_verdict"],
          f"{rec['mechanism_verdict']}")
    fd = floor_rec["per_prompt_delta"]
    check("per-prompt deltas equal sign_floor.json",
          set(fd) == set(rec["per_prompt_delta"]) and all(rel_close(fd[i], rec["per_prompt_delta"][i], 1e-9) or
                                                         abs(fd[i] - rec["per_prompt_delta"][i]) < 1e-12 for i in fd),
          f"{len(fd)} reported, {len(rec['per_prompt_delta'])} recomputed")
    check("sign counts equal sign_floor.json",
          (floor_rec["delta_negative"], floor_rec["delta_positive"], floor_rec["delta_zero"], floor_rec["floor"]) ==
          (rec["delta_negative"], rec["delta_positive"], rec["delta_zero"], FLOOR),
          f"recomputed {rec['delta_negative']} negative, {rec['delta_positive']} positive, {rec['delta_zero']} zero")
    check("sign test p equals sign_floor.json", rel_close(rec["sign_test_p_two_sided"], floor_rec["sign_test_p_two_sided"], 1e-9),
          f"recomputed {rec['sign_test_p_two_sided']:.3e}")
    check("protocol verdict (interval plus sign floor) equals sign_floor.json",
          rec["protocol_verdict"] == floor_rec["protocol_verdict"] and floor_rec["sealed_script_verdict"] == p["verdict"],
          f"recomputed {rec['protocol_verdict']}")
    check("data/prompts.jsonl hash equals PROTOCOL.md and the seal", data.get("prompts_sha256") == protocol_hash,
          f"{data.get('prompts_sha256')}")
    return checks, rec


def corruptions(data, analysis, floor_rec):
    """Each yields (name, data, analysis, sign_floor) with one planted fault."""
    d = copy.deepcopy(data)
    d["runs"]["1.5B"][0], d["runs"]["1.5B"][1] = d["runs"]["1.5B"][1], d["runs"]["1.5B"][0]
    yield "reorder: swap the first two 1.5B rows", d, analysis, floor_rec
    d = copy.deepcopy(data)
    d["runs"]["1.5B"][3]["encoders"]["character_level"]["total_nats"] *= 1.01
    yield "score change: 1.5B character-level total NLL of one prompt up 1%", d, analysis, floor_rec
    d = copy.deepcopy(data)
    enc = d["runs"]["1.5B"][3]["encoders"]["character_level"]
    enc["total_nats"] *= 0.99
    enc["per_token_ppl"] = math.exp(enc["total_nats"] / enc["n_tokens"])
    enc["bits_per_byte"] = enc["total_nats"] / (math.log(2) * d["runs"]["1.5B"][3]["n_bytes"])
    yield "score change with consistent perplexity and bits per byte", d, analysis, floor_rec
    d = copy.deepcopy(data)
    outsider = next(r for r in data["prompts"] if r["split"] == "dev")
    d["runs"]["0.5B"][5]["arxiv_id"] = outsider["arxiv_id"]
    yield "membership change: one 0.5B row relabelled as a development prompt", d, analysis, floor_rec
    d = copy.deepcopy(data)
    d["runs"]["0.5B"][-1] = copy.deepcopy(d["runs"]["0.5B"][0])
    yield "membership change: last 0.5B row replaced by a duplicate", d, analysis, floor_rec
    d = copy.deepcopy(data)
    row = d["runs"]["1.5B"][7]
    row["category"] = next(c for c in sorted({r["category"] for r in data["prompts"]}) if c != row["category"])
    yield "label flip: category of one 1.5B row", d, analysis, floor_rec
    d = copy.deepcopy(data)
    e = d["runs"]["1.5B"][0]["encoders"]
    e["standard"], e["left_to_right"] = e["left_to_right"], e["standard"]
    yield "label flip: standard and left to right swapped in one 1.5B row", d, analysis, floor_rec
    a = copy.deepcopy(analysis)
    a["primary"]["verdict"] = "shrinks"
    yield "label flip: reported primary verdict", data, a, floor_rec
    f = copy.deepcopy(floor_rec)
    f["delta_positive"] -= 1
    f["delta_negative"] += 1
    yield "reported count change: one positive delta counted as negative", data, analysis, f


def validate(ext_root, analysis_path, floor_path, with_corruptions=True):
    data = load_inputs(ext_root)
    data["prompts_sha256"] = sha256(os.path.join(PKG, "data", "prompts.jsonl"))
    with open(os.path.join(PKG, "PROTOCOL.md")) as f:
        protocol_hash = re.search(r"data/prompts\.jsonl` \(sha256 ([0-9a-f]{64})\)", f.read()).group(1)
    with open(os.path.join(PKG, "results", "freeze.json")) as f:
        sealed_hash = json.load(f)["files"]["data/prompts.jsonl"]
    with open(analysis_path) as f:
        analysis = json.load(f)
    with open(floor_path) as f:
        floor_rec = json.load(f)
    checks, rec = run_checks(data, analysis, floor_rec, protocol_hash if protocol_hash == sealed_hash else None)
    tests = []
    if with_corruptions:
        for name, d, a, fr in corruptions(data, analysis, floor_rec):
            failed = [c["name"] for c in run_checks(d, a, fr, protocol_hash)[0] if not c["ok"]]
            tests.append({"name": name, "rejected": bool(failed), "failed_checks": failed})
    return data, checks, rec, tests


def main():
    out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else "results/extension-validation.json"
    ext = os.path.join(PKG, "results", "extension")
    inputs = [os.path.join(ext, s, n) for s in SIZES for n in ("per_prompt.jsonl", "progress.jsonl")]
    inputs += [os.path.join(ext, "analysis.json"), os.path.join(PKG, "results", "amendment-1", "sign_floor.json"),
               os.path.join(PKG, "data", "prompts.jsonl"), os.path.join(PKG, "PROTOCOL.md"),
               os.path.join(PKG, "results", "freeze.json")]
    _, checks, rec, tests = validate(ext, inputs[4], inputs[5])
    passed = all(c["ok"] for c in checks) and bool(tests) and all(t["rejected"] for t in tests)
    record = {
        "validator": "validate/validate_extension.py",
        "label": "separately implemented local validation",
        "inputs": {os.path.relpath(p, PKG): sha256(p) for p in inputs},
        "passed": passed,
        "checks": checks,
        "corruption_tests": tests,
        "recomputed": None if rec is None else {k: v for k, v in rec.items() if k != "per_prompt_delta"},
        "not_checked": ["per-token NLL values (not stored in per_prompt.jsonl)",
                        "the word-initial mask itself (only its consistency with total NLL)"],
    }
    with open(os.path.join(PKG, out), "x") as f:
        json.dump(record, f, indent=1)
        f.write("\n")
    print(json.dumps({"passed": passed, "failed_checks": [c["name"] for c in checks if not c["ok"]],
                      "corruptions_rejected": f"{sum(t['rejected'] for t in tests)} of {len(tests)}",
                      "primary_endpoint": None if rec is None else rec["primary_endpoint"]}, indent=1))
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
