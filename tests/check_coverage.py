"""Check statement and branch coverage separately in pytest-cov's XML report."""

from pathlib import Path
from xml.etree import ElementTree


def main() -> None:
    report = ElementTree.parse(Path("coverage.xml")).getroot()
    failures = []
    for metric, minimum in (("lines", 95), ("branches", 90)):
        covered = int(report.attrib[f"{metric}-covered"])
        total = int(report.attrib[f"{metric}-valid"])
        if total <= 0:
            raise SystemExit(f"No {metric} measured. Check the coverage configuration.")
        print(f"{metric} {covered}/{total} ({100 * covered / total:.2f}%, minimum {minimum}%)")
        if 100 * covered < minimum * total:
            failures.append(metric)
    if failures:
        raise SystemExit("Coverage below minimum for " + ", ".join(failures))


if __name__ == "__main__":
    main()
