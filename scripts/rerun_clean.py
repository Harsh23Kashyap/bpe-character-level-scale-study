"""Clean rerun of the sealed pipeline into results/rerun/ without editing any sealed file.

python -B rerun_clean.py run {0.5B,1.5B}   (scripts/run_extension.py, output in results/rerun/results/extension/<size>)
python -B rerun_clean.py analyze           (scripts/analyze_extension.py, then scripts/sign_floor.py, on the rerun outputs)

Each script is loaded from its file unchanged; only its output root moves to results/rerun, which mirrors the
package layout so the sealed path joins still apply. The seal is checked before anything runs.
"""
import importlib.util
import os
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RERUN = os.path.join(PKG, "results", "rerun")


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(PKG, "scripts", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run(size):
    runner = load("run_extension")
    broken = runner.integrity.check_seal(PKG) if os.path.exists(os.path.join(PKG, "results", "freeze.json")) else ["no seal"]
    if broken:
        sys.exit(f"seal broken: {broken}")
    out_dir = os.path.join(RERUN, "results", "extension", size)
    if os.path.exists(out_dir):
        sys.exit(f"refusing to overwrite {out_dir}")
    runner.preflight = lambda pkg, s: out_dir
    runner.main(size)


def analyze():
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(PKG)), "toolkit"))
    from prt import integrity
    broken = integrity.check_seal(PKG)
    if broken:
        sys.exit(f"seal broken: {broken}")
    analysis = load("analyze_extension")
    analysis.PKG = RERUN
    analysis.main()
    floor = load("sign_floor")
    floor.PKG = RERUN
    floor.EXT = os.path.join(RERUN, "results", "extension")
    floor.main()


if __name__ == "__main__":
    if sys.argv[1:2] == ["run"] and len(sys.argv) == 3 and sys.argv[2] in ("0.5B", "1.5B"):
        run(sys.argv[2])
    elif sys.argv[1:] == ["analyze"]:
        analyze()
    else:
        sys.exit("usage: rerun_clean.py run {0.5B,1.5B} | analyze")
