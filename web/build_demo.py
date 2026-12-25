"""Build the hosted demo: a static site where the Python engine runs in the browser (Pyodide).

Usage: python3 -m web.build_demo [output folder]
"""

import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "web" / "static"
PYODIDE_URL = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.js"


def engine_files() -> list[Path]:
    package = ROOT / "football_sim"
    return sorted([
        *package.rglob("*.py"),
        package / "data" / "teams.json",
        ROOT / "web" / "__init__.py",
        ROOT / "web" / "api.py",
    ])


def build(output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    for name in ("app.js", "style.css"):
        shutil.copy(STATIC / name, output / name)
    shutil.copy(ROOT / "web" / "demo" / "boot.js", output / "boot.js")

    page = (STATIC / "index.html").read_text(encoding="utf-8")
    scripts = f'<script src="{PYODIDE_URL}"></script>\n<script src="boot.js"></script>\n'
    marker = '<script src="app.js"></script>'
    assert marker in page, "index.html no longer loads app.js the way the build expects"
    (output / "index.html").write_text(page.replace(marker, scripts + marker), encoding="utf-8")

    with zipfile.ZipFile(output / "engine.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        for path in engine_files():
            archive.write(path, path.relative_to(ROOT).as_posix())
    (output / ".nojekyll").touch()


if __name__ == "__main__":
    build(Path(sys.argv[1] if len(sys.argv) > 1 else "_site"))
