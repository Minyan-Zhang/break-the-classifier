from __future__ import annotations

import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

REQUIRED_FILES = [
    "app.py",
    "database.py",
    "classifier.py",
    "image_transforms.py",
    "static/index.html",
    "static/app.js",
    "tests/test_api.py",
    "tests/test_image_transforms.py",
    "tests/test_scoring.py",
]


def main() -> None:
    missing_files = []
    for filename in REQUIRED_FILES:
        if not (ROOT / filename).exists():
            missing_files.append(filename)

    html = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
    javascript = (ROOT / "static" / "app.js").read_text(encoding="utf-8")

    html_ids = set(re.findall(r'id="([^"]+)"', html))
    referenced_ids = set(re.findall(r'getElement\("([^"]+)"\)', javascript))
    missing_html_ids = sorted(referenced_ids - html_ids)

    old_imports = []
    for path in ROOT.rglob("*.py"):
        if ".venv" in path.parts or "__pycache__" in path.parts:
            continue
        text = path.read_text(encoding="utf-8")
        old_import_pattern = r"^\s*(from core import|import core(?:\s|$))"
        if re.search(old_import_pattern, text, flags=re.MULTILINE):
            old_imports.append(path.relative_to(ROOT).as_posix())

    report = {
        "required_files": len(REQUIRED_FILES),
        "missing_files": missing_files,
        "html_ids": len(html_ids),
        "javascript_id_references": len(referenced_ids),
        "missing_html_ids": missing_html_ids,
        "old_core_imports": old_imports,
        "javascript_lines": len(javascript.splitlines()),
        "javascript_arrow_functions": javascript.count("=>"),
    }
    print(json.dumps(report, indent=2))

    if missing_files or missing_html_ids or old_imports:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
