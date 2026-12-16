"""The portfolio's Satya Desk booth reads /agent/stream from another site, so the API must send CORS headers to the listed origins only."""
from pathlib import Path

from fastapi.testclient import TestClient

from satyasutra import __version__
from satyasutra.api.app import create_app
from satyasutra.config import load_config
from satyasutra.ledger import SQLiteLedgerStore

CONFIG = Path(__file__).resolve().parents[2] / "config"


def client(tmp_path):
    cfg = load_config(CONFIG)
    return TestClient(create_app(cfg, SQLiteLedgerStore(tmp_path / "l.sqlite3", code_version=__version__))), cfg


def test_listed_origin_may_read_get_responses(tmp_path):
    c, cfg = client(tmp_path)
    origin = cfg.runtime.cors.allow_origins[0]
    r = c.get("/health", headers={"Origin": origin})
    assert r.status_code == 200 and r.headers.get("access-control-allow-origin") == origin
    assert "access-control-allow-credentials" not in r.headers


def test_other_origins_get_no_cors_header(tmp_path):
    c, _ = client(tmp_path)
    r = c.get("/health", headers={"Origin": "https://not-listed.example"})
    assert "access-control-allow-origin" not in r.headers


def test_preflight_allows_get_only(tmp_path):
    c, cfg = client(tmp_path)
    origin = cfg.runtime.cors.allow_origins[0]
    ok = c.options("/agent/stream", headers={"Origin": origin, "Access-Control-Request-Method": "GET"})
    assert ok.status_code == 200
    refused = c.options("/verify", headers={"Origin": origin, "Access-Control-Request-Method": "POST"})
    assert refused.status_code == 400
