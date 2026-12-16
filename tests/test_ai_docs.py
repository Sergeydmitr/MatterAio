import re
import subprocess
import sys
from pathlib import Path
from shutil import copytree
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]


def test_ai_exports_match_documentation(tmp_path: Path) -> None:
    for folder in ("ai", "docs", "examples", "scripts"):
        copytree(ROOT / folder, tmp_path / folder)
    (tmp_path / "zensical.toml").write_bytes((ROOT / "zensical.toml").read_bytes())
    command = [sys.executable, str(tmp_path / "scripts/build_ai_docs.py")]
    subprocess.run(command, check=True)
    site = tmp_path / "site"
    index = (site / "llms.txt").read_text(encoding="utf-8")
    full = (site / "llms-full.txt").read_text(encoding="utf-8")
    assert index.startswith("# MatterAio\n")
    for link in re.findall(r"\]\(([^)]+)\)", index):
        path = urlparse(link).path.removeprefix("/MatterAio/")
        assert (site / path).read_text(encoding="utf-8").strip() in full
    assert "--8<--" not in full
    assert all(link.startswith("https://") for link in re.findall(r"\]\(([^)]+)\)", full))
    for example in (tmp_path / "examples").glob("*.py"):
        assert example.read_text(encoding="utf-8").strip() in full

    (tmp_path / "ai/guides.md").write_text("stale", encoding="utf-8")
    result = subprocess.run(command, capture_output=True)
    assert result.returncode != 0
    assert b"--update" in result.stderr
