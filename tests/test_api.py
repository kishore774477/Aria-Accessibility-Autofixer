from fastapi.testclient import TestClient
from aria.server import create_app


def make_client():
    return TestClient(create_app(precompute=False))


def test_meta_lists_samples():
    client = make_client()
    r = client.get("/api/meta")
    assert r.status_code == 200
    assert len(r.json()["samples"]) == 3


def test_get_unknown_sample_is_404():
    client = make_client()
    r = client.get("/api/sample/does-not-exist")
    assert r.status_code == 404


def test_scan_endpoint():
    client = make_client()
    r = client.post("/api/scan", json={"html": '<img src="a.jpg">'})
    assert r.status_code == 200
    body = r.json()
    assert any(i["check"] == "missing_alt" for i in body["issues"])
    assert body["score"] < 100


def test_fix_endpoint_improves_score():
    client = make_client()
    r = client.post("/api/fix", json={"html": '<img src="a.jpg"><html></html>'})
    assert r.status_code == 200
    body = r.json()
    assert body["after"]["score"] >= body["before"]["score"]
    assert "alt=" in body["fixed_html"]


def test_sweep_endpoint():
    client = make_client()
    r = client.get("/api/sweep")
    assert r.status_code == 200
    body = r.json()
    assert body["detection"]["precision"] == 1.0
