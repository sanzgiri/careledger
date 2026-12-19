"""Unit tests for CareLedger data layer, GIS proximity, semantic policy RAG, ROI simulator, fund-braiding, and ADK v2 swarm."""

from __future__ import annotations

from careledger_agent.agent import root_agent
from careledger.tools.agent_tools import (
    braid_funding_package,
    compare_states,
    query_county_gis_hotspots,
    query_state_funding_audit,
    search_ffpsa_clearinghouse,
    simulate_budget_reallocation,
)


def test_51_jurisdictions_and_pnw_flags() -> None:
    res = query_state_funding_audit(top_n=51)
    assert res["count"] == 51
    summary = res["national_summary"]
    assert summary["total_foster_care_population"] > 300_000
    assert summary["est_unclaimed_ffpsa_usd"] > 250_000_000

    by_code = {s["state_code"]: s for s in res["states"]}
    assert "Wyatt B." in by_code["OR"]["court_oversight_case"]
    assert "AFCARS" in by_code["WA"]["data_quality_note"]
    assert by_code["CA"]["foster_care_population"] > by_code["TX"]["foster_care_population"]
    assert by_code["WV"]["rate_per_1000_children"] > 15.0


def test_compare_pnw_and_national_benchmarks() -> None:
    comp = compare_states(["OR", "WA", "CA", "TX", "WV"])
    assert len(comp["states"]) == 5
    assert comp["highlights"]["highest_per_capita_strain"]["state"] == "West Virginia"
    assert comp["highlights"]["largest_unclaimed_ffpsa_match"]["unclaimed_usd"] > 0


def test_county_gis_hotspots_and_provider_proximity() -> None:
    pnw = query_county_gis_hotspots(region="PNW", limit=20)
    assert pnw["count"] >= 18
    assert len(pnw["top_hotspot_nearby_providers"]) >= 1

    # GIS radius search near Portland, OR
    near_pdx = query_county_gis_hotspots(near_lat=45.52, near_lon=-122.68, radius_km=80.0)
    names = [c["county_name"] for c in near_pdx["counties"]]
    assert "Multnomah County" in names
    assert all(c["distance_km"] <= 80.0 for c in near_pdx["counties"])


def test_ffpsa_clearinghouse_semantic_search() -> None:
    res = search_ffpsa_clearinghouse(query="1996 AFDC lookback delinked Title IV-E prevention", state_code="OR")
    assert res["count"] >= 1
    titles = " ".join(r["title"] for r in res["results"])
    assert "AFDC" in titles or "Wyatt B." in titles or "Homebuilders" in titles


def test_mode1_budget_reallocation_simulator() -> None:
    sim = simulate_budget_reallocation(state_code="OR", shift_congregate_pct=25.0, target_focus="balanced")
    imp = sim["projected_impact"]
    assert imp["children_diverted_from_congregate_care"] > 100
    assert imp["at_risk_families_served_upstream"] == imp["children_diverted_from_congregate_care"] * 3
    assert imp["new_federal_title_ive_ffpsa_match_usd"] > 0
    assert imp["net_annual_savings_reinvestable_usd"] > 0
    assert imp["state_roi_multiple"] > 1.5
    assert len(sim["recommended_clearinghouse_interventions"]) >= 3


def test_mode2_fund_braiding_kinship_and_aging_out() -> None:
    kin = braid_funding_package(
        persona="kinship_caregiver",
        state_code="OR",
        county_name="Marion County",
        child_ages=[7, 11],
    )
    assert kin["total_annual_funding_unlocked_usd"] >= 50_000
    assert len(kin["braided_funding_streams"]) == 5
    assert len(kin["nearest_gis_providers"]) >= 1
    assert len(kin["action_checklist"]) >= 4

    youth = braid_funding_package(
        persona="aging_out_youth",
        state_code="OR",
        county_name="Multnomah County",
        child_ages=[18],
        attending_college_or_training=True,
        housing_risk=True,
    )
    assert youth["total_annual_funding_unlocked_usd"] >= 40_000
    progs = " ".join(s["program"] for s in youth["braided_funding_streams"])
    assert "HUD Foster Youth to Independence" in progs
    assert "Medicaid Coverage to Age 26" in progs
    assert "ETV" in progs


def test_adk_v2_swarm_structure() -> None:
    assert root_agent.name == "careledger_orchestrator"
    sub_names = {a.name for a in root_agent.sub_agents}
    assert sub_names == {
        "funding_auditor_agent",
        "policy_architect_agent",
        "reallocation_brief_agent",
        "fund_braiding_agent",
    }
