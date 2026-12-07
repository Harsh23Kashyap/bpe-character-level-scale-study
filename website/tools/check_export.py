"""Check an exported prompt record against the site's data file.

Usage, from the package folder: python3 website/tools/check_export.py <export.json> [data.json]
The data file defaults to website/dist/data.json, then website/public/data.json. Exit 0 when every check passes.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ENCODERS = ("standard", "left_to_right", "character_level")
COMPARED = ("character_level", "left_to_right")


def default_data():
    for rel in ("../dist/data.json", "../public/data.json"):
        path = os.path.normpath(os.path.join(HERE, rel))
        if os.path.exists(path):
            return path
    raise SystemExit("FAIL no data.json found; build the site first")


def close(a, b):
    return isinstance(a, (int, float)) and abs(a - b) <= 1e-9 * max(1.0, abs(b))


def main(argv):
    if len(argv) < 2:
        raise SystemExit(__doc__)
    rec = json.load(open(argv[1]))
    data = json.load(open(argv[2] if len(argv) > 2 else default_data()))
    problems = []
    if rec.get("schema") != 1 or rec.get("record") != "prompt":
        problems.append("not a prompt record with schema 1")
    if rec.get("package_version") != data["package_version"]:
        problems.append("package_version differs from the data file")
    if rec.get("data_sha256") != data["data_sha256"]:
        problems.append("data_sha256 differs from the data file")
    known = {c["id"] for c in data["claims"]}
    if not rec.get("claim_ids") or not set(rec["claim_ids"]) <= known:
        problems.append("claim_ids missing or not in the data file")
    if rec.get("compare_encoder") not in COMPARED:
        problems.append("compare_encoder is not character_level or left_to_right")
    cases = {c["arxiv_id"]: c for c in data["cases"]}
    case = cases.get(rec.get("arxiv_id"))
    if case is None:
        problems.append("arxiv_id is not one of the evaluation prompts")
    else:
        if rec.get("category") != case["category"] or rec.get("n_bytes") != case["n_bytes"]:
            problems.append("category or n_bytes differs")
        for z in data["sizes"]:
            for enc in ENCODERS:
                for k, v in case["sizes"][z][enc].items():
                    got = rec.get("sizes", {}).get(z, {}).get(enc, {}).get(k)
                    if not close(got, v):
                        problems.append(f"{z} {enc} {k} differs")
        for enc in COMPARED:
            g = {}
            for z in data["sizes"]:
                e = rec.get("sizes", {}).get(z, {})
                try:
                    g[z] = math.log(e[enc]["per_token_ppl"]) - math.log(e["standard"]["per_token_ppl"])
                except (KeyError, TypeError, ValueError):
                    problems.append(f"{z} {enc} perplexity missing")
                    continue
                if not close(rec.get("gap", {}).get(enc, {}).get(z), g[z]):
                    problems.append(f"{enc} gap at {z} does not follow from the exported perplexities")
            if len(g) == 2 and not close(rec.get("delta", {}).get(enc), g["1.5B"] - g["0.5B"]):
                problems.append(f"{enc} delta does not follow from the exported gaps")
        if not close(rec.get("mechanism"), case["mechanism"]):
            problems.append("mechanism differs")
    for p in problems:
        print("FAIL", p)
    print("export check", "FAIL" if problems else "PASS", rec.get("arxiv_id", "?"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
