# validate

Standard library only; neither script imports the producer code.

- `validate_extension.py [--out <file>]`: recomputes the primary endpoint, control, mechanism check, sign counts, cohort rule and hashes from the raw run files (37 checks at the last run, plus 9 planted corruptions that must be rejected). The default output is `results/extension-validation.json`; pass `--out "$(mktemp -d)/validation.json"` to check without touching the saved record.
- `compare_rerun.py`: compares the clean rerun in `results/rerun/` with the sealed run by the `PROTOCOL.md` tolerance and writes `results/rerun.json` once.
