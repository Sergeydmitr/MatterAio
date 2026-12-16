"""Export plain Markdown from the Zensical sources for Context7 and GitHub Pages."""

import argparse
import re
import tomllib
from pathlib import Path
from textwrap import dedent
from urllib.parse import urljoin

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
GUIDES = ROOT / "ai/guides.md"
PROJECT = tomllib.loads((ROOT / "zensical.toml").read_text(encoding="utf-8"))["project"]
BASE = PROJECT["site_url"]
GROUPS = {
    "Getting started": ["quickstart", "bot", "examples"],
    "API reference": [
        "endpoints",
        "endpoints/users",
        "endpoints/teams",
        "endpoints/channels",
        "endpoints/posts",
        "endpoints/reactions",
        "endpoints/files",
        "endpoints/websocket",
    ],
    "Compatibility": ["compatibility"],
}


def markdown(page: str) -> str:
    source = (DOCS / f"{page}.md").read_text(encoding="utf-8")
    # Flatten the tab and note blocks before inserting verbatim Python examples.
    source = re.sub(
        r'^(?:===|!!! note) "([^"]+)"\n((?:(?:    .*|)\n)+)',
        lambda m: f"**{m[1]}**\n\n{dedent(m[2]).lstrip()}",
        source,
        flags=re.MULTILINE,
    )
    source = re.sub(r"^(```python) .*$", r"\1", source, flags=re.MULTILINE)
    source = re.sub(r" \{#[\w-]+\}$", "", source, flags=re.MULTILINE)
    source = re.sub(
        r"\]\(((?:[.\w-]+/)*[.\w-]+)\.md(#[\w-]+)?\)",
        lambda m: "](" + urljoin(BASE + page + ".md", m[1] + "/") + (m[2] or "") + ")",
        source,
    )
    return re.sub(
        r'^--8<-- "([\w-]+\.py)"$',
        lambda m: (ROOT / "examples" / m[1]).read_text(encoding="utf-8").rstrip(),
        source,
        flags=re.MULTILINE,
    ).strip()


def build(site: Path, update: bool) -> None:
    pages = {name: markdown(name) for group in GROUPS.values() for name in group}
    guides = "\n\n".join(pages[name] for name in GROUPS["Getting started"]) + "\n"
    if update:
        GUIDES.write_text(guides, encoding="utf-8")
    elif not GUIDES.exists() or GUIDES.read_text(encoding="utf-8") != guides:
        raise SystemExit("Run python scripts/build_ai_docs.py --update and commit ai/guides.md")

    intro = f"# {PROJECT['site_name']}\n\n> {PROJECT['site_description']}"
    index = [intro, "Requires Python 3.11+. Install with `python -m pip install matteraio`."]
    for group, names in GROUPS.items():
        links = []
        for name in names:
            text = pages[name]
            title = text.splitlines()[0].removeprefix("# ")
            links.append(f"- [{title}]({BASE}{name}.md)")
            path = site / f"{name}.md"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text + "\n", encoding="utf-8")
        index.append(f"## {group}\n\n" + "\n".join(links))
    index.append(f"## Optional\n\n- [Complete user documentation]({BASE}llms-full.txt)")
    (site / "llms.txt").write_text("\n\n".join(index) + "\n", encoding="utf-8")
    full = "\n\n".join([intro, *pages.values()])
    (site / "llms-full.txt").write_text(full + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--update", action="store_true", help="Refresh the Context7 guide")
    build(ROOT / "site", parser.parse_args().update)
