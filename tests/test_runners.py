import json
import os
import sys

import pytest

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "scripts"))
import run_extension as R  # noqa: E402


def make_pkg(tmp_path, seal_files=None):
    pkg = tmp_path / "pkg"
    (pkg / "results").mkdir(parents=True)
    (pkg / "PROTOCOL.md").write_text("sealed text\n")
    if seal_files is not None:
        from prt import integrity
        integrity.seal(str(pkg), seal_files)
    return pkg


def test_preflight_refuses_without_seal(tmp_path):
    pkg = make_pkg(tmp_path)
    with pytest.raises(SystemExit, match="no seal"):
        R.preflight(str(pkg), "0.5B")


def test_preflight_refuses_broken_seal(tmp_path):
    pkg = make_pkg(tmp_path, ["PROTOCOL.md"])
    (pkg / "PROTOCOL.md").write_text("edited after the seal\n")
    with pytest.raises(SystemExit, match="seal broken"):
        R.preflight(str(pkg), "0.5B")


def test_preflight_refuses_overwrite(tmp_path):
    pkg = make_pkg(tmp_path, ["PROTOCOL.md"])
    (pkg / "results" / "extension" / "0.5B").mkdir(parents=True)
    with pytest.raises(SystemExit, match="refusing to overwrite"):
        R.preflight(str(pkg), "0.5B")


def test_preflight_passes_on_intact_seal(tmp_path):
    pkg = make_pkg(tmp_path, ["PROTOCOL.md"])
    assert R.preflight(str(pkg), "1.5B").endswith(os.path.join("extension", "1.5B"))


def test_cohort_is_30_eval_prompts_disjoint_from_dev():
    rows = R.cohort(PKG)
    assert len(rows) == 30
    assert all(r["split"] == "eval" for r in rows)
    with open(os.path.join(PKG, "data", "prompts.jsonl")) as f:
        dev = {r["arxiv_id"] for r in map(json.loads, f) if r["split"] == "dev"}
    assert not dev & {r["arxiv_id"] for r in rows}
    assert {r["category"] for r in rows} == {"cs.CL", "math.PR", "astro-ph.GA", "q-bio.NC", "econ.EM",
                                              "cond-mat.mtrl-sci"}


def _rec(aid, char_ppl, std_ppl, ltr_ppl, inner, initial):
    return {"arxiv_id": aid, "encoders": {
        "standard": {"per_token_ppl": std_ppl},
        "left_to_right": {"per_token_ppl": ltr_ppl},
        "character_level": {"per_token_ppl": char_ppl, "mean_nll_word_internal": inner,
                            "mean_nll_word_initial": initial}}}


def test_analysis_on_synthetic_runs_and_refuses_overwrite(tmp_path, monkeypatch):
    import analyze_extension as A
    for size, char_ppl, inner in (("0.5B", 1000.0, 10.0), ("1.5B", 100.0, 7.0)):
        d = tmp_path / "results" / "extension" / size
        d.mkdir(parents=True)
        with open(d / "per_prompt.jsonl", "w") as f:
            for k in range(8):
                f.write(json.dumps(_rec(f"id{k}", char_ppl * (1 + k / 100), 20.0, 30.0, inner, 1.0)) + "\n")
    monkeypatch.setattr(A, "PKG", str(tmp_path))
    A.main()
    out = json.load(open(tmp_path / "results" / "extension" / "analysis.json"))
    assert out["primary"]["verdict"] == "shrinks"
    assert out["mechanism_internal_minus_initial_drop"]["median"] > 0
    with pytest.raises(FileExistsError):
        A.main()
