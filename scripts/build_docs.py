"""Build both languages and link each page to its translation."""

import os
import shutil
import subprocess
import tomllib
from pathlib import Path
from xml.etree import ElementTree

from build_ai_docs import ROOT, build

SITE = ROOT / "site"
RU = SITE / "ru"


def pages(directory: Path) -> set[Path]:
    return {page.relative_to(directory) for page in directory.rglob("index.html")}


def main() -> None:
    urls = {}
    english: set[Path] = set()
    for lang, config in (("en", "zensical.toml"), ("ru", "zensical.ru.toml")):
        project = tomllib.loads((ROOT / config).read_text(encoding="utf-8"))["project"]
        urls[lang] = project["site_url"]
        subprocess.run(
            ["zensical", "build", "--clean", "--strict", "-f", config], cwd=ROOT, check=True
        )
        if lang == "en":
            english = pages(SITE)

    russian = pages(RU)
    if english != russian:
        raise SystemExit(f"Unpaired documentation pages: {english ^ russian}")
    for asset in ("theme.css", "mark.svg"):
        shutil.copyfile(SITE / "assets" / asset, RU / "assets" / asset)

    # Zensical uses the language root for both the menu and the hreflang link.
    for page in russian:
        for directory in (SITE, RU):
            path = directory / page
            html = path.read_text(encoding="utf-8")
            for lang, base in urls.items():
                target = f'href="{base}" hreflang="{lang}"'
                if html.count(target) < 2:
                    raise SystemExit(f"Missing language links for {lang} in {path}")
                url = base + page.as_posix().removesuffix("index.html")
                destination = (RU if lang == "ru" else SITE) / page.parent
                relative = Path(os.path.relpath(destination, path.parent)).as_posix() + "/"
                html = html.replace(f"<a {target}", f'<a href="{relative}" hreflang="{lang}"')
                html = html.replace(target, f'href="{url}" hreflang="{lang}"')
            path.write_text(html, encoding="utf-8")

    ElementTree.register_namespace("", "http://www.sitemaps.org/schemas/sitemap/0.9")
    sitemap = ElementTree.parse(SITE / "sitemap.xml")
    sitemap.getroot().extend(ElementTree.parse(RU / "sitemap.xml").getroot())
    sitemap.write(SITE / "sitemap.xml", encoding="utf-8", xml_declaration=True)
    build(SITE, update=False)


if __name__ == "__main__":
    main()
