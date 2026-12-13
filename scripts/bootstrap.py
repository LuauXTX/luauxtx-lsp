"""Fetch the exact analysis engine and its pinned official Luau submodule."""
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
dependency = json.loads((ROOT / "dependencies.json").read_text())["luau-lsp"]
target = ROOT / "local/upstream"

def git(*args, cwd=ROOT):
    return subprocess.check_output(["git", "-c", "core.hooksPath=", *map(str, args)], cwd=cwd, text=True).strip()

if not target.exists():
    target.parent.mkdir(exist_ok=True)
    # A no-checkout clone reports every tracked file as deleted to the safety check below.
    git("clone", dependency["repository"], target)
if git("rev-parse", "HEAD", cwd=target) != dependency["revision"]:
    if git("status", "--porcelain", cwd=target):
        raise SystemExit("Analysis engine has local changes; refusing to replace it")
    git("fetch", "origin", dependency["revision"], cwd=target)
    git("checkout", "--detach", dependency["revision"], cwd=target)
git("submodule", "update", "--init", "--recursive", cwd=target)
assert git("rev-parse", "HEAD", cwd=target / "luau") == dependency["luauRevision"]
print("Pinned luau-lsp/Luau dependencies verified")
