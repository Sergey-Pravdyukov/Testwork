from __future__ import annotations

from fastapi.testclient import TestClient


def test_auth_required(client: TestClient) -> None:
    r = client.get("/buildings")
    assert r.status_code == 401
    data = r.json()
    assert data["error"]["code"] == "invalid_api_key"


def test_happy_path_search_and_get_by_id(client: TestClient) -> None:
    headers = {"X-API-Key": "dev-key"}

    r = client.get("/organizations/search", params={"q": "Организация"}, headers=headers)
    assert r.status_code == 200, r.text
    items = r.json()
    assert isinstance(items, list) and len(items) > 0

    org_id = items[0]["id"]
    r = client.get(f"/organizations/{org_id}", headers=headers)
    assert r.status_code == 200, r.text
    org = r.json()
    assert "building" in org
    assert "phones" in org
    assert "activities" in org
