import json
import subprocess
import sys
import zipfile

from web import api, build_demo

PLAY_ONE_STEP = """
import json
from web import api
match = json.loads(api.handle_json("/api/match", json.dumps({"home": "FC Barcelona", "away": "Real Madrid", "seed": 1})))
step = json.loads(api.handle_json(f"/api/match/{match['match_id']}/step", "{}"))
print(step["event"]["text"])
"""


def test_api_answers_without_an_http_server():
    teams = json.loads(api.handle_json("/api/teams"))
    assert len(teams) == 23
    assert api.handle("/api/nothing")[0] == 404


def test_demo_build_is_complete_and_its_engine_runs_on_its_own(tmp_path):
    site = tmp_path / "site"
    build_demo.build(site)
    page = (site / "index.html").read_text(encoding="utf-8")
    assert page.index("pyodide.js") < page.index("boot.js") < page.index("app.js")
    assert 'href="/' not in page and 'src="/' not in page  # works under a sub path on GitHub Pages
    assert {"app.js", "style.css", "boot.js", "engine.zip"} <= {p.name for p in site.iterdir()}

    # Run from the archive alone, as the browser does.
    engine = tmp_path / "engine"
    with zipfile.ZipFile(site / "engine.zip") as archive:
        archive.extractall(engine)
    done = subprocess.run(
        [sys.executable, "-I", "-c", f"import sys; sys.path.insert(0, {str(engine)!r})\n{PLAY_ONE_STEP}"],
        capture_output=True, text=True, cwd=engine,
    )
    assert done.returncode == 0, done.stderr
    assert done.stdout.strip()
