from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "MSc_project_SOURCE_SUBMISSION_DRAFT.zip"
PREFIX = "break-the-classifier"

EXCLUDED_DIRS = {
    ".venv", "__pycache__", ".pytest_cache", "data", "qa-render", "qa-render-2",
    "qa-dissertation-pass1", "pdf-qa-pages", "pdf-qa-pages-final", "pdf-qa-sheets",
    "pdf-qa-sheets-final", "qa-academic-revision", "qa-academic-revision-2",
}
EXCLUDED_NAMES = {
    "MSc_project_SUBMISSION_DRAFT.docx", "MSc_project_SUBMISSION_DRAFT.pdf",
    "MSc_project_ACADEMIC_STYLE_REVISED.docx",
    "MSc_project_ACADEMIC_STYLE_REVISED.pdf",
    "MSc_project_SOURCE_SUBMISSION_DRAFT.zip", "iterative-design-and-evaluation.docx",
    "iterative-design-and-evaluation.pdf", "mobile-screenshot.png", "ui-screenshot.png",
    "server-8771.log", "server-8771.err",
}
EXCLUDED_PREFIXES = ("synthetic-",)
EXCLUDED_SUFFIXES = (".pyc", ".sqlite3", ".db", ".log")


def included_files() -> list[Path]:
    files = []
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        relative = path.relative_to(ROOT)
        if any(part in EXCLUDED_DIRS for part in relative.parts):
            continue
        if path.name in EXCLUDED_NAMES or path.name.startswith(EXCLUDED_PREFIXES) or path.name.endswith(EXCLUDED_SUFFIXES):
            continue
        files.append(path)
    return sorted(files, key=lambda path: path.as_posix().lower())


def build() -> None:
    files = included_files()
    manifest = {
        "project": "Break the Classifier v3",
        "package_type": "source and reproducibility evidence",
        "exclusions": "Virtual environments, caches, local databases, synthetic v2 fixtures, QA renders and dissertation deliverables",
        "files": [
            {
                "path": path.relative_to(ROOT).as_posix(),
                "bytes": path.stat().st_size,
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            }
            for path in files
        ],
    }
    with zipfile.ZipFile(OUTPUT, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in files:
            arcname = f"{PREFIX}/{path.relative_to(ROOT).as_posix()}"
            archive.write(path, arcname)
        archive.writestr(f"{PREFIX}/submission-manifest.json", json.dumps(manifest, indent=2))
    print(f"{OUTPUT} ({OUTPUT.stat().st_size / 1024 / 1024:.2f} MiB, {len(files) + 1} entries)")


if __name__ == "__main__":
    build()
