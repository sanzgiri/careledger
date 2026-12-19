"""FastAPI integration tests for CareLedger web API and dashboard."""

from __future__ import annotations

from fastapi.testclient import TestClient

from careledger.web.app import app

client = TestClient(app)


def test_index_and_health() -> None:
    r_idx = client.get("/")
    assert r_idx.status_code == 200
    assert "CareLedger" in r_idx.text

    r_health = client.get("/api/health")
    assert r_health.status_code == 200
    data = r_health.json()
    assert data["status"] == "ok"
    assert data["national_summary"]["jurisdictions_covered"] == 51


def test_states_compare_counties_clearinghouse_endpoints() -> None:
    assert client.get("/api/states?region=PNW").json()["count"] == 3
    assert len(client.get("/api/compare?codes=OR,WA,CA,TX,WV").json()["states"]) == 5
    assert client.get("/api/counties?state_code=OR").json()["count"] == 10
    assert client.get("/api/clearinghouse?q=Wyatt+B+Oregon").json()["count"] >= 1


def test_simulate_braid_and_chat_endpoints() -> None:
    sim = client.post(
        "/api/simulate",
        json={"state_code": "TX", "shift_congregate_pct": 30.0, "target_focus": "behavioral_health"},
    )
    assert sim.status_code == 200
    assert sim.json()["projected_impact"]["new_federal_title_ive_ffpsa_match_usd"] > 0

    braid = client.post(
        "/api/braid",
        json={
            "persona": "aging_out_youth",
            "state_code": "WA",
            "county_name": "King County",
            "child_ages": [18],
            "housing_risk": True,
            "attending_college_or_training": True,
        },
    )
    assert braid.status_code == 200
    assert braid.json()["total_annual_funding_unlocked_usd"] >= 40_000

    chat = client.post(
        "/api/chat",
        json={"message": "Audit Oregon under Wyatt B. and show top county hotspots", "state_code": "OR"},
    )
    assert chat.status_code == 200
    body = chat.json()
    assert "Oregon" in body["reply"]
    assert "Wyatt B." in body["reply"]


def test_export_memo_packet_and_provenance() -> None:
    memo = client.post(
        "/api/export/memo",
        json={"state_code": "OR", "shift_congregate_pct": 25.0, "target_focus": "balanced"},
    )
    assert memo.status_code == 200
    assert memo.json()["filename"].endswith(".md")
    assert "AFDC" in memo.json()["markdown"]

    packet = client.post(
        "/api/export/packet",
        json={"persona": "aging_out_youth", "state_code": "OR", "county_name": "Multnomah County", "child_ages": [18]},
    )
    assert packet.status_code == 200
    assert "HUD Foster Youth to Independence" in packet.json()["markdown"]

    prov = client.get("/api/provenance?state_code=OR")
    assert prov.status_code == 200
    assert "ST_DISTANCE" in prov.json()["bigquery_gis_sql"]
    assert "VECTOR_SEARCH" in prov.json()["bigquery_vector_search_sql"]
