import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def code_blocks(text: str) -> list[str]:
    return re.findall(r"```[^\n]*\n(.*?)```", text, re.DOTALL)


def test_readme_language_links_and_examples() -> None:
    readmes = list(ROOT.glob("README*.md"))
    examples = code_blocks((ROOT / "README.md").read_text(encoding="utf-8"))
    for path in readmes:
        text = path.read_text(encoding="utf-8")
        assert code_blocks(text) == examples, path
        for other in readmes:
            if other != path:
                assert f"/blob/main/{other.name})" in text, path


def test_russian_pages_match_english_examples_and_api_tables() -> None:
    docs = ROOT / "docs"
    ru = ROOT / "docs-ru"
    pages = {p.relative_to(docs) for p in docs.rglob("*.md")}
    assert pages == {p.relative_to(ru) for p in ru.rglob("*.md")}
    for page in pages:
        source = (docs / page).read_text(encoding="utf-8")
        translation = (ru / page).read_text(encoding="utf-8")
        assert code_blocks(translation) == code_blocks(source), page
        if page.parent.name == "endpoints":
            signature = r"^\| `[^|]+\| `[^|]+\|"
            assert re.findall(signature, translation, re.M) == re.findall(signature, source, re.M)
