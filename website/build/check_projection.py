"""Compare every field in dist/data.json back to claims.json and results/. Exit 1 on any difference."""
import hashlib
import json
import math
import os
import statistics
import sys

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DIST = os.path.join(os.path.dirname(__file__), "..", "dist", "data.json")
TOL = 1e-12


def rows(rel):
    with open(os.path.join(PKG, rel)) as f:
        return [json.loads(line) for line in f if line.strip()]


def close(a, b):
    return abs(a - b) <= TOL * max(1.0, abs(a), abs(b))


def main():
    data = json.load(open(DIST))
    problems = []
    body = {k: v for k, v in data.items() if k != "data_sha256"}
    if hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest() != data["data_sha256"]:
        problems.append("data_sha256 does not match the data")

    claims = {c["id"]: c for c in json.load(open(os.path.join(PKG, "claims.json")))["claims"]}
    if len(data["claims"]) != len(claims):
        problems.append("claim count differs from claims.json")
    for c in data["claims"]:
        src = claims.get(c["id"])
        if not src:
            problems.append(f"claim {c['id']} not in claims.json")
        elif any(src[k] != c[k] for k in ("text", "label", "evidence", "display_values")):
            problems.append(f"claim {c['id']} differs from claims.json")

    prompts = {p["arxiv_id"]: p for p in rows("data/prompts.jsonl")}
    raw = {z: {r["arxiv_id"]: r for r in rows(f"results/extension/{z}/per_prompt.jsonl")} for z in data["sizes"]}
    if [c["arxiv_id"] for c in data["cases"]] != list(raw["0.5B"]):
        problems.append("case ids or order differ from results/extension/0.5B/per_prompt.jsonl")
    for case in data["cases"]:
        pid = case["arxiv_id"]
        src = {z: raw[z][pid] for z in data["sizes"]}
        if case["prompt"] != prompts[pid]["prompt"] or case["category"] != src["0.5B"]["category"] or case["n_bytes"] != src["0.5B"]["n_bytes"]:
            problems.append(f"{pid}: prompt, category or bytes differ")
        for z in data["sizes"]:
            for enc, vals in case["sizes"][z].items():
                for k, v in vals.items():
                    if not close(v, src[z]["encoders"][enc][k]):
                        problems.append(f"{pid} {z} {enc} {k} differs")
        for enc in ("character_level", "left_to_right"):
            g = {z: math.log(src[z]["encoders"][enc]["per_token_ppl"]) - math.log(src[z]["encoders"]["standard"]["per_token_ppl"]) for z in data["sizes"]}
            if not all(close(case["gap"][enc][z], g[z]) for z in g) or not close(case["delta"][enc], g["1.5B"] - g["0.5B"]):
                problems.append(f"{pid} {enc} gap or delta differs")

    analysis = json.load(open(os.path.join(PKG, "results", "extension", "analysis.json")))
    med = lambda xs: statistics.median(xs)
    checks = [
        ("primary median", med([c["delta"]["character_level"] for c in data["cases"]]), analysis["primary"]["median"]),
        ("control median", med([c["delta"]["left_to_right"] for c in data["cases"]]), analysis["control_left_to_right_delta"]["median"]),
        ("gap 0.5B median", med([c["gap"]["character_level"]["0.5B"] for c in data["cases"]]), analysis["gap_char_0.5B_median"]),
        ("gap 1.5B median", med([c["gap"]["character_level"]["1.5B"] for c in data["cases"]]), analysis["gap_char_1.5B_median"]),
        ("mechanism median", med([c["mechanism"] for c in data["cases"]]), analysis["mechanism_internal_minus_initial_drop"]["median"]),
    ]
    for name, got, want in checks:
        if abs(got - want) > 1e-9:
            problems.append(f"{name} {got} differs from analysis.json {want}")
    for p in problems:
        print("FAIL", p)
    print("projection check", "FAIL" if problems else "PASS", f"({len(data['cases'])} cases, {len(data['claims'])} claims, {len(checks)} medians)")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
