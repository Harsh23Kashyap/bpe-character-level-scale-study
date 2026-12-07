"""Write public/data.json from validated results only. Fails if a validation did not pass or its input hash changed."""
import hashlib
import json
import math
import os

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(os.path.dirname(__file__), "..", "public", "data.json")
SIZES = ("0.5B", "1.5B")
ENCODERS = ("standard", "left_to_right", "character_level")
CLAIM_KEYS = ("id", "text", "label", "evidence", "display_values")


def sha256(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def rows(rel):
    with open(os.path.join(PKG, rel)) as f:
        return [json.loads(line) for line in f if line.strip()]


def gap(rec, encoder):
    """g: log per-token perplexity of the encoder minus that of standard, in nats per token."""
    e = rec["encoders"]
    return math.log(e[encoder]["per_token_ppl"]) - math.log(e["standard"]["per_token_ppl"])


def build_cases():
    prompts = {p["arxiv_id"]: p for p in rows("data/prompts.jsonl")}
    runs = {z: rows(f"results/extension/{z}/per_prompt.jsonl") for z in SIZES}
    by_id = {z: {r["arxiv_id"]: r for r in runs[z]} for z in SIZES}
    assert [r["arxiv_id"] for r in runs["0.5B"]] == [r["arxiv_id"] for r in runs["1.5B"]], "size runs list different prompts"
    cases = []
    for rec in runs["0.5B"]:
        pid = rec["arxiv_id"]
        big = by_id["1.5B"][pid]
        assert big["n_bytes"] == rec["n_bytes"]
        sizes = {}
        for z, r in (("0.5B", rec), ("1.5B", big)):
            sizes[z] = {enc: {k: r["encoders"][enc][k] for k in ("n_tokens", "per_token_ppl", "bits_per_byte")} for enc in ENCODERS}
            ch = r["encoders"]["character_level"]
            sizes[z]["character_level"]["mean_nll_word_initial"] = ch["mean_nll_word_initial"]
            sizes[z]["character_level"]["mean_nll_word_internal"] = ch["mean_nll_word_internal"]
        g = {enc: {z: gap(r, enc) for z, r in (("0.5B", rec), ("1.5B", big))} for enc in ("character_level", "left_to_right")}
        small_ch, big_ch = rec["encoders"]["character_level"], big["encoders"]["character_level"]
        internal_drop = small_ch["mean_nll_word_internal"] - big_ch["mean_nll_word_internal"]
        initial_drop = small_ch["mean_nll_word_initial"] - big_ch["mean_nll_word_initial"]
        cases.append({
            "arxiv_id": pid,
            "category": rec["category"],
            "prompt": prompts[pid]["prompt"],
            "n_bytes": rec["n_bytes"],
            "sizes": sizes,
            "gap": g,
            "delta": {enc: g[enc]["1.5B"] - g[enc]["0.5B"] for enc in g},
            "mechanism": internal_drop - initial_drop,
        })
    return cases


def main():
    validations = [f for f in os.listdir(os.path.join(PKG, "results")) if f.endswith("-validation.json")]
    assert validations, "no validation results"
    for name in validations:
        rec = json.load(open(os.path.join(PKG, "results", name)))
        assert rec["passed"] is True, f"{name} did not pass"
        for rel, digest in rec["inputs"].items():
            assert sha256(os.path.join(PKG, rel)) == digest, f"{rel} changed after {name}"
    rerun = json.load(open(os.path.join(PKG, "results", "rerun.json")))
    assert rerun["matched"] is True, "clean rerun did not match"
    claims = json.load(open(os.path.join(PKG, "claims.json")))["claims"]
    data = {
        "schema": 1,
        "package_version": "1.0.0",
        "claims": [{k: c[k] for k in CLAIM_KEYS} for c in claims],
        "sizes": list(SIZES),
        "cases": build_cases(),
    }
    body = json.dumps(data, sort_keys=True)
    data["data_sha256"] = hashlib.sha256(body.encode()).hexdigest()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(data, f, indent=1)
    print("wrote", os.path.relpath(OUT, PKG), len(data["cases"]), "cases")


if __name__ == "__main__":
    main()
