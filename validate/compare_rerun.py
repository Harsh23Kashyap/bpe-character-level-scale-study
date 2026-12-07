"""Compare the clean rerun in results/rerun/ with the sealed run by the PROTOCOL.md rerun tolerance.

python3 validate/compare_rerun.py   (writes results/rerun.json once)

Rule: every prompt's total NLL within 1e-4 relative at both sizes, and the same primary and mechanism verdicts.
Token counts, bytes and prompt order must match exactly. Timings are excluded.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import validate_extension as V  # noqa: E402

PKG = V.PKG
REL_TOL = 1e-4
ORIG = os.path.join(PKG, "results", "extension")
RERUN_ROOT = os.path.join(PKG, "results", "rerun", "results")
RERUN = os.path.join(RERUN_ROOT, "extension")
ENV = ("/usr/bin/env PYTHONDONTWRITEBYTECODE=1 PYTHONPYCACHEPREFIX=$P/results/rerun/no-pycache "
       "HF_HOME=$P/results/rerun/empty-hf-home XDG_CACHE_HOME=$P/results/rerun/empty-cache HF_HUB_OFFLINE=1 "
       "TRANSFORMERS_OFFLINE=1")


def rel(a, b):
    return abs(a - b) / max(abs(a), abs(b), 1e-300)


def main():
    orig, new = V.load_inputs(ORIG), V.load_inputs(RERUN)
    differences, worst = [], {}
    for s in V.SIZES:
        a, b = orig["runs"][s], new["runs"][s]
        if [r["arxiv_id"] for r in a] != [r["arxiv_id"] for r in b]:
            differences.append(f"{s}: prompt ids or order differ")
            continue
        for ra, rb in zip(a, b):
            if ra["n_bytes"] != rb["n_bytes"] or ra["category"] != rb["category"]:
                differences.append(f"{s}/{ra['arxiv_id']}: n_bytes or category differ")
            for e in V.ENCODERS:
                ea, eb = ra["encoders"][e], rb["encoders"][e]
                if ea["n_tokens"] != eb["n_tokens"]:
                    differences.append(f"{s}/{ra['arxiv_id']}/{e}: n_tokens {ea['n_tokens']} against {eb['n_tokens']}")
                for k in ("total_nats", "mean_nll_word_initial", "mean_nll_word_internal"):
                    if k in ea:
                        d = rel(ea[k], eb[k])
                        worst[f"{s}/{e}/{k}"] = max(worst.get(f"{s}/{e}/{k}", 0.0), d)
                        if d > REL_TOL:
                            differences.append(f"{s}/{ra['arxiv_id']}/{e}/{k}: relative difference {d:.2e}")
    with open(os.path.join(ORIG, "analysis.json")) as f:
        orig_analysis = json.load(f)
    with open(os.path.join(PKG, "results", "amendment-1", "sign_floor.json")) as f:
        orig_floor = json.load(f)
    with open(os.path.join(RERUN, "analysis.json")) as f:
        new_analysis = json.load(f)
    with open(os.path.join(RERUN_ROOT, "amendment-1", "sign_floor.json")) as f:
        new_floor = json.load(f)
    rec_orig, rec_new = V.recompute(orig["runs"]), V.recompute(new["runs"])
    verdicts = {
        "primary_protocol_verdict": {"sealed run": orig_floor["protocol_verdict"], "rerun": new_floor["protocol_verdict"],
                                     "rerun recomputed by validator": rec_new["protocol_verdict"]},
        "primary_interval_verdict": {"sealed run": orig_analysis["primary"]["verdict"],
                                     "rerun": new_analysis["primary"]["verdict"]},
        "mechanism_verdict": {"sealed run": rec_orig["mechanism_verdict"], "rerun": rec_new["mechanism_verdict"]},
    }
    for name, v in verdicts.items():
        if len(set(v.values())) != 1:
            differences.append(f"{name} differs: {v}")
    _, checks, _, _ = V.validate(RERUN, os.path.join(RERUN, "analysis.json"),
                                 os.path.join(RERUN_ROOT, "amendment-1", "sign_floor.json"), with_corruptions=False)
    failed = [c["name"] for c in checks if not c["ok"]]
    if failed:
        differences.append(f"validator checks failing on the rerun outputs: {failed}")
    pkg = "P=."
    record = {
        "label": "clean rerun",
        "environment": "the same locked environment (environment/.venv from environment/uv.lock, no rebuild); "
                       "python -B with PYTHONDONTWRITEBYTECODE=1 and PYTHONPYCACHEPREFIX at an empty path, so no "
                       "existing bytecode is read or written; HF_HOME and XDG_CACHE_HOME at empty paths; "
                       "HF_HUB_OFFLINE=1 and TRANSFORMERS_OFFLINE=1; models read from the same local snapshots",
        "commands": [
            f"cd ../../toolkit && {pkg} && python3 -m prt heavy -- {ENV} "
            f"$P/environment/.venv/bin/python -B $P/scripts/with_receipt.py $P/results/rerun/receipts/rerun-{s}.json.gz "
            f"-- $P/environment/.venv/bin/python -B $P/scripts/rerun_clean.py run {s}" for s in V.SIZES
        ] + [f"{pkg} && {ENV} $P/environment/.venv/bin/python -B $P/scripts/rerun_clean.py analyze",
             "python3 -B validate/compare_rerun.py"],
        "methods_rerun": ["standard", "character_level", "left_to_right (control)", "sealed analysis",
                          "AMENDMENT-1 sign floor"],
        "rerun_directory": "results/rerun/results/",
        "compared": [f"results/extension/{s}/per_prompt.jsonl: arxiv_id order, category, n_bytes, "
                     f"encoders.<all 3>.n_tokens, encoders.<all 3>.total_nats, "
                     f"encoders.character_level.mean_nll_word_initial and mean_nll_word_internal" for s in V.SIZES]
                    + ["analysis.json primary.verdict", "sign_floor.json protocol_verdict", "mechanism verdict"],
        "excluded_fields": ["seconds (per_prompt.jsonl and progress.jsonl)"],
        "tolerances": {"total_nats and the two mean NLL fields": f"{REL_TOL} relative (PROTOCOL.md, Rerun tolerance)",
                       "ids, order, category, n_bytes, n_tokens, verdicts": "exact"},
        "values_compared": sum(len(orig["runs"][s]) for s in V.SIZES) * 3,
        "max_relative_difference": worst,
        "verdicts": verdicts,
        "rerun_primary": {"median": new_analysis["primary"]["median"], "ci95_bootstrap": new_analysis["primary"]["ci95_bootstrap"]},
        "matched": not differences,
        "differences": differences,
    }
    with open(os.path.join(PKG, "results", "rerun.json"), "x") as f:
        json.dump(record, f, indent=1)
        f.write("\n")
    print(json.dumps({"matched": record["matched"], "differences": differences[:10],
                      "max_relative_difference": worst}, indent=1))


if __name__ == "__main__":
    main()
