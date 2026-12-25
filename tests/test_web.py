import json
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from web import server


@pytest.fixture(scope="module")
def base_url():
    httpd = ThreadingHTTPServer(("localhost", 0), server.Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://localhost:{httpd.server_port}"
    httpd.shutdown()
    httpd.server_close()


def call(base_url, path, body=None):
    data = None if body is None else json.dumps(body).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request(base_url + path, data=data)) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()


def post(base_url, path, body=None):
    status, payload = call(base_url, path, body or {})
    return status, json.loads(payload)


def start(base_url, seed=3):
    status, match = post(base_url, "/api/match", {"home": "FC Barcelona", "away": "Real Madrid", "seed": seed})
    assert status == 200
    return match


@pytest.mark.parametrize("path", ["/", "/app.js", "/style.css", "/api/teams"])
def test_pages_are_served(base_url, path):
    assert call(base_url, path)[0] == 200


def test_files_outside_the_allow_list_are_not_served(base_url):
    assert call(base_url, "/../server.py")[0] == 404


def test_a_full_match_returns_commentary_and_stats_from_python(base_url):
    match_id = start(base_url)["match_id"]
    halftimes = 0
    for _ in range(600):
        _, step = post(base_url, f"/api/match/{match_id}/step")
        halftimes += step["halftime"]
        assert step["event"]["text"]
        if step["finished"]:
            break
    assert step["finished"] and halftimes == 1
    assert step["stats"]["home"]["goals"] == step["event"]["home_score"]
    assert post(base_url, f"/api/match/{match_id}/step")[1]["event"] is None


def test_substitution_updates_this_match_only(base_url):
    match = start(base_url)
    out = match["home"]["players"][-1]["name"]
    status, reply = post(
        base_url, f"/api/match/{match['match_id']}/substitute",
        {"side": "home", "out_name": out, "bench_index": 3},
    )
    assert status == 200 and reply["home"]["subs_used"] == 1
    assert out not in [p["name"] for p in reply["home"]["players"]]
    assert out in [p["name"] for p in start(base_url)["home"]["players"]]


def test_bad_requests_are_reported(base_url):
    assert post(base_url, "/api/match", {"home": "FC Barcelona", "away": "FC Barcelona"})[0] == 400
    assert post(base_url, "/api/match/nope/step")[0] == 404
    match_id = start(base_url)["match_id"]
    assert post(base_url, f"/api/match/{match_id}/substitute", {"side": "home"})[0] == 400
