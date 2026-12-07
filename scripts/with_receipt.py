"""Run one command and keep a gzip receipt: python with_receipt.py <receipt.json.gz> -- <cmd ...>"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "toolkit"))
from prt import integrity  # noqa: E402

receipt, sep, cmd = sys.argv[1], sys.argv[2], sys.argv[3:]
assert sep == "--" and cmd
clean_env = {k: v for k, v in os.environ.items() if not k.startswith(("AWS_", "HF_TOKEN", "GITHUB_"))}
clean_env["HF_HUB_OFFLINE"] = "1"
r = integrity.run_with_receipt(cmd, receipt, timeout=3600, env=clean_env)
print(r["returncode"], r["seconds"], r["stdout"][-2000:], r["stderr"][-2000:])
sys.exit(0 if r["returncode"] == 0 else 1)
