"""Typed tool functions used by CareLedger's ADK v2 agents and FastAPI endpoints."""

from __future__ import annotations

from typing import Any

from careledger.data.db import get_db


def query_state_funding_audit(
    state_code: str = "",
    region: str = "",
    sort_by: str = "dollar_to_stability_gap_score",
    top_n: int = 10,
) -> dict[str, Any]:
    """Query CareLedger's 50-state + DC funding-vs-outcome audit ledger (BigQuery / SQLite mirror).

    Args:
        state_code: Optional 2-letter state code (e.g., 'OR', 'WA', 'CA', 'TX', 'WV').
        region: Optional region filter ('PNW', 'West', 'South', 'Midwest', 'Northeast').
        sort_by: Metric to rank by ('dollar_to_stability_gap_score', 'foster_care_population',
            'total_system_spend_usd', 'spend_per_child_usd', 'unclaimed_ffpsa_est_usd',
            'rate_per_1000_children', 'congregate_care_pct', 'aging_out_annual').
        top_n: Maximum number of states to return (1-51).

    Returns:
        Dictionary with national summary, active backend, and ranked state audit records.
    """
    db = get_db()
    rows = db.get_states(
        state_code=state_code.strip() or None,
        region=region.strip() or None,
        sort_by=sort_by,
        limit=max(1, min(int(top_n), 51)),
    )
    return {
        "backend": db.active_backend,
        "count": len(rows),
        "national_summary": db.get_national_summary(),
        "states": rows,
    }


def compare_states(state_codes: list[str]) -> dict[str, Any]:
    """Compare child-welfare funding vs. outcomes across multiple US states side-by-side.

    Args:
        state_codes: List of 2-letter state codes (e.g., ['OR', 'WA', 'CA', 'TX', 'WV']).

    Returns:
        Structured comparison including highest gap score, highest unclaimed FFPSA match,
        and per-state fiscal/outcome metrics.
    """
    db = get_db()
    cleaned = [c.strip().upper() for c in state_codes if c and c.strip()]
    if not cleaned:
        cleaned = ["OR", "WA", "CA", "TX", "WV"]

    records = []
    for code in cleaned:
        found = db.get_states(state_code=code, limit=1)
        if found:
            records.append(found[0])

    if not records:
        return {"error": f"No states found matching {cleaned}", "states": []}

    worst_gap = max(records, key=lambda r: r["dollar_to_stability_gap_score"])
    biggest_unclaimed = max(records, key=lambda r: r["unclaimed_ffpsa_est_usd"])
    highest_per_capita = max(records, key=lambda r: r["rate_per_1000_children"])

    return {
        "backend": db.active_backend,
        "compared_codes": [r["state_code"] for r in records],
        "highlights": {
            "worst_dollar_to_stability_gap": {
                "state": worst_gap["state_name"],
                "score": worst_gap["dollar_to_stability_gap_score"],
            },
            "largest_unclaimed_ffpsa_match": {
                "state": biggest_unclaimed["state_name"],
                "unclaimed_usd": biggest_unclaimed["unclaimed_ffpsa_est_usd"],
            },
            "highest_per_capita_strain": {
                "state": highest_per_capita["state_name"],
                "rate_per_1000": highest_per_capita["rate_per_1000_children"],
            },
        },
        "states": records,
    }


def query_county_gis_hotspots(
    state_code: str = "",
    region: str = "",
    min_svi: float = 0.0,
    near_lat: float | None = None,
    near_lon: float | None = None,
    radius_km: float | None = None,
    limit: int = 12,
) -> dict[str, Any]:
    """Query county-level GIS foster-care hotspots (CDC SVI, SAMHSA clinics, foster-bed deficits).

    Also returns nearby spatial care/funding hubs (Kinship Navigators, SAMHSA trauma clinics,
    HUD FYI Housing Authorities, ILP centers) for the top hotspot.

    Args:
        state_code: Optional 2-letter state code (e.g., 'OR', 'WA', 'ID', 'CA', 'TX', 'WV').
        region: Optional region ('PNW', 'West', 'South').
        min_svi: Minimum CDC Social Vulnerability Index threshold (0.0 to 1.0).
        near_lat: Optional latitude for GIS radius filter.
        near_lon: Optional longitude for GIS radius filter.
        radius_km: Optional search radius in kilometers when near_lat/near_lon are provided.
        limit: Max county records to return.
    """
    db = get_db()
    counties = db.get_county_hotspots(
        state_code=state_code.strip() or None,
        region=region.strip() or None,
        min_svi=float(min_svi),
        near_lat=near_lat,
        near_lon=near_lon,
        radius_km=radius_km,
        limit=max(1, min(int(limit), 30)),
    )
    nearby_providers: list[dict[str, Any]] = []
    if counties:
        top = counties[0]
        nearby_providers = db.find_nearby_providers(
            lat=top["lat"],
            lon=top["lon"],
            radius_km=160.0,
            state_code=top["state_code"],
            limit=5,
        )
    return {
        "backend": db.active_backend,
        "count": len(counties),
        "counties": counties,
        "top_hotspot_nearby_providers": nearby_providers,
    }


def search_ffpsa_clearinghouse(
    query: str,
    domain: str = "",
    state_code: str = "",
    top_k: int = 5,
) -> dict[str, Any]:
    """Semantic search over the HHS Title IV-E FFPSA Prevention Services Clearinghouse & policy rules.

    Args:
        query: Natural-language policy or intervention query (e.g., 'prevent teen congregate care
            hotel stays Oregon Wyatt B', 'kinship grandparent funding TANF KinGAP', 'aging out HUD FYI').
        domain: Optional domain filter ('mental_health', 'substance_use', 'in_home_parenting',
            'kinship', 'aging_out', 'housing', 'court_reform').
        state_code: Optional 2-letter state code to prioritize state-specific policies (e.g., 'OR').
        top_k: Number of top matching interventions/statutes to return.
    """
    db = get_db()
    matches = db.search_policies_and_clearinghouse(
        query=query,
        domain=domain.strip() or None,
        state_code=state_code.strip() or None,
        top_k=max(1, min(int(top_k), 12)),
    )
    return {
        "backend": db.active_backend,
        "query": query,
        "count": len(matches),
        "results": matches,
    }


def simulate_budget_reallocation(
    state_code: str = "OR",
    shift_congregate_pct: float = 25.0,
    target_focus: str = "balanced",
) -> dict[str, Any]:
    """Mode 1 ROI Simulator: Model shifting reactive congregate/hotel care spend into FFPSA prevention & kinship.

    Computes real fiscal & child-stability impact including NEW 50% federal Title IV-E prevention
    matching dollars unlocked (delinked from the 1996 AFDC income lookback!).

    Args:
        state_code: 2-letter US state code (default 'OR').
        shift_congregate_pct: Percentage of current congregate/group-home placements to divert upstream (5-60).
        target_focus: Strategy focus ('balanced', 'kinship', 'behavioral_health', 'substance_use').
    """
    db = get_db()
    rows = db.get_states(state_code=state_code.upper(), limit=1)
    if not rows:
        return {"error": f"Unknown state code: {state_code}"}
    st = rows[0]

    pct = max(5.0, min(float(shift_congregate_pct), 60.0))
    congregate_kids = max(1, round(st["foster_care_population"] * (st["congregate_care_pct"] / 100.0)))
    diverted_kids = max(1, round(congregate_kids * (pct / 100.0)))

    # Benchmark annual costs: congregate/residential/hotel care (~$118k/yr) vs. upstream braided prevention+kinship
    congregate_annual_cost = 118_000.0
    upstream_unit_cost_map = {
        "balanced": 11_800.0,        # FFPSA intervention (~$5.5k) + Kinship support/navigator (~$6.3k)
        "kinship": 10_400.0,         # Kinship Navigator + expedited KinGAP/TANF wraparound
        "behavioral_health": 13_900.0,  # MST/FFT + TF-CBT + Medicaid EPSDT crisis wraparound
        "substance_use": 9_800.0,    # Motivational Interviewing + Healthy Families + recovery peer support
    }
    focus_key = target_focus if target_focus in upstream_unit_cost_map else "balanced"
    upstream_unit_cost = upstream_unit_cost_map[focus_key]

    gross_reactive_freed = diverted_kids * congregate_annual_cost
    # Also expand upstream prevention to 3x as many at-risk candidate families (preventing entry altogether!)
    prevention_candidates_served = diverted_kids * 3
    gross_upstream_program_cost = prevention_candidates_served * upstream_unit_cost

    # 50% uncapped federal Title IV-E FFPSA reimbursement (delinked from 1996 AFDC lookback!)
    new_federal_ffpsa_match = round(gross_upstream_program_cost * 0.50, 0)
    net_state_upstream_cost = round(gross_upstream_program_cost - new_federal_ffpsa_match, 0)
    net_total_taxpayer_savings = round(gross_reactive_freed - net_state_upstream_cost, 0)
    roi_multiple = round(gross_reactive_freed / max(net_state_upstream_cost, 1.0), 2)

    projected_congregate_pct = round(st["congregate_care_pct"] * (1.0 - pct / 100.0), 1)
    projected_kinship_pct = round(min(60.0, st["kinship_placement_pct"] + (pct * 0.22)), 1)
    projected_ffpsa_pct = round(min(85.0, st["ffpsa_prevention_claim_pct"] + (pct * 0.75)), 1)

    query_map = {
        "balanced": f"{st['state_name']} FFPSA prevention kinship MST Homebuilders AFDC lookback",
        "kinship": "kinship navigator KinGAP TANF relative licensing",
        "behavioral_health": "Multisystemic Therapy Functional Family Therapy Trauma-Focused CBT EPSDT",
        "substance_use": "Motivational Interviewing substance use Healthy Families parenting",
    }
    recommended_programs = db.search_policies_and_clearinghouse(
        query=query_map[focus_key],
        state_code=st["state_code"],
        top_k=4,
    )

    return {
        "state_code": st["state_code"],
        "state_name": st["state_name"],
        "court_oversight_case": st["court_oversight_case"],
        "parameters": {
            "shift_congregate_pct": pct,
            "target_focus": focus_key,
        },
        "baseline": {
            "foster_care_population": st["foster_care_population"],
            "estimated_congregate_kids": congregate_kids,
            "congregate_care_pct": st["congregate_care_pct"],
            "kinship_placement_pct": st["kinship_placement_pct"],
            "ffpsa_prevention_claim_pct": st["ffpsa_prevention_claim_pct"],
            "unclaimed_ffpsa_est_usd": st["unclaimed_ffpsa_est_usd"],
            "dollar_to_stability_gap_score": st["dollar_to_stability_gap_score"],
        },
        "projected_impact": {
            "children_diverted_from_congregate_care": diverted_kids,
            "at_risk_families_served_upstream": prevention_candidates_served,
            "reactive_congregate_spend_freed_usd": round(gross_reactive_freed, 0),
            "gross_upstream_investment_usd": round(gross_upstream_program_cost, 0),
            "new_federal_title_ive_ffpsa_match_usd": new_federal_ffpsa_match,
            "net_state_cost_after_federal_match_usd": net_state_upstream_cost,
            "net_annual_savings_reinvestable_usd": net_total_taxpayer_savings,
            "state_roi_multiple": roi_multiple,
            "projected_congregate_care_pct": projected_congregate_pct,
            "projected_kinship_placement_pct": projected_kinship_pct,
            "projected_ffpsa_claim_pct": projected_ffpsa_pct,
        },
        "recommended_clearinghouse_interventions": [
            {
                "doc_id": p["doc_id"],
                "title": p["title"],
                "rating": p["clearinghouse_rating"],
                "federal_match_pct": p["federal_match_pct"],
                "est_annual_cost_per_child_usd": p["est_annual_cost_per_child_usd"],
                "citation": p["citation"],
            }
            for p in recommended_programs
        ],
    }


def braid_funding_package(
    persona: str = "kinship_caregiver",
    state_code: str = "OR",
    county_name: str = "Multnomah County",
    child_ages: list[int] | None = None,
    needs: list[str] | None = None,
    attending_college_or_training: bool = True,
    housing_risk: bool = True,
) -> dict[str, Any]:
    """Mode 2 Live Fund-Braiding Navigator: Unlock stacked, already-funded federal/state streams.

    Args:
        persona: Either 'kinship_caregiver' (relative stepping in to keep children out of stranger/group care)
            or 'aging_out_youth' (youth ages 16-26 navigating the foster-care exit cliff).
        state_code: 2-letter US state code (e.g., 'OR', 'WA', 'ID', 'CA', 'TX', 'WV').
        county_name: County name for GIS provider proximity matching (e.g., 'Multnomah County', 'Marion County').
        child_ages: List of child/youth ages (defaults to [7, 11] for kinship or [18] for aging_out_youth).
        needs: Specific needs (e.g., ['trauma_therapy', 'housing', 'childcare', 'college']).
        attending_college_or_training: For aging_out_youth, whether enrolled/planning college or trade training.
        housing_risk: Whether housing deposit/voucher stabilization is needed.
    """
    db = get_db()
    st_code = (state_code or "OR").strip().upper()
    persona_key = persona.strip().lower()
    if persona_key not in ("kinship_caregiver", "aging_out_youth"):
        persona_key = "kinship_caregiver"

    ages = child_ages if child_ages else ([7, 11] if persona_key == "kinship_caregiver" else [18])
    num_kids = max(1, len(ages))
    need_set = {n.strip().lower() for n in (needs or [])}

    # Resolve county coordinates for GIS provider lookup
    counties = db.get_county_hotspots(state_code=st_code, limit=30)
    matched_county = None
    for c in counties:
        if county_name and county_name.lower() in c["county_name"].lower():
            matched_county = c
            break
    if matched_county is None and counties:
        matched_county = counties[0]

    state_rows = db.get_states(state_code=st_code, limit=1)
    state_info = state_rows[0] if state_rows else {"state_name": st_code, "lat": 44.0, "lon": -120.5}
    lat = matched_county["lat"] if matched_county else state_info["lat"]
    lon = matched_county["lon"] if matched_county else state_info["lon"]
    resolved_county = matched_county["county_name"] if matched_county else (county_name or f"{state_info['state_name']} Statewide")

    providers = db.find_nearby_providers(lat=lat, lon=lon, radius_km=220.0, state_code=st_code, limit=5)
    if not providers:
        providers = db.find_nearby_providers(lat=lat, lon=lon, radius_km=800.0, limit=4)

    streams: list[dict[str, Any]] = []
    checklist: list[dict[str, str]] = []

    if persona_key == "kinship_caregiver":
        # 1. Immediate TANF Child-Only Non-Needy Relative Grant
        tanf_annual = 5_400 * num_kids
        streams.append(
            {
                "program": "TANF Child-Only (Non-Needy Relative Caregiver) Cash Grant",
                "assistance_listing": "93.558 (Federal TANF)",
                "estimated_annual_value_usd": tanf_annual,
                "funding_level": "Federal -> State",
                "why_eligible": "Counts ONLY the children's income (zero caregiver income limit, no work requirement). Starts immediately before foster licensing completes.",
                "citation": "42 U.S.C. §601 et seq.",
            }
        )
        # 2. Expedited Title IV-E Kinship Licensing -> Monthly Maintenance / KinGAP
        kingap_annual = 9_600 * num_kids
        streams.append(
            {
                "program": "Title IV-E Kinship Maintenance -> KinGAP Guardianship Subsidy",
                "assistance_listing": "93.658 / 93.090 (Title IV-E)",
                "estimated_annual_value_usd": kingap_annual,
                "funding_level": "Federal (50%-76% FMAP) + State",
                "why_eligible": "2023 federal HHS rule allows simplified kinship-specific licensing standards; unlocks monthly maintenance stipends now and permanent KinGAP subsidies after 6 months.",
                "citation": "42 U.S.C. §673(d); 45 CFR §1355.20",
            }
        )
        # 3. FFPSA In-Home Prevention (50% Federal Match, NO 1996 AFDC lookback)
        ffpsa_val = 4_900 * num_kids
        ffpsa_prog = "Homebuilders + Trauma-Focused CBT (TF-CBT)" if any(a >= 6 for a in ages) else "Healthy Families America + PCIT"
        streams.append(
            {
                "program": f"FFPSA Evidence-Based In-Home Support ({ffpsa_prog})",
                "assistance_listing": "93.658 (Title IV-E Prevention — 50% Federal Match)",
                "estimated_annual_value_usd": ffpsa_val,
                "funding_level": "Federal (50% uncapped) + State",
                "why_eligible": "Delinked from 1996 AFDC lookback; funds in-home trauma therapy, sibling stabilization, and caregiver coaching to keep children with kin.",
                "citation": "Social Security Act §471(e) (FFPSA Clearinghouse Well-Supported)",
            }
        )
        # 4. Medicaid EPSDT Comprehensive Pediatric Coverage
        epsdt_val = 7_500 * num_kids
        streams.append(
            {
                "program": "Medicaid EPSDT Pediatric Medical, Dental & Trauma Behavioral Health",
                "assistance_listing": "93.778 (Medicaid EPSDT)",
                "estimated_annual_value_usd": epsdt_val,
                "funding_level": "Federal + State Entitlement",
                "why_eligible": "Mandatory coverage for ALL medically necessary pediatric mental health, developmental, dental, and crisis wraparound care under age 21.",
                "citation": "42 U.S.C. §1396d(r)",
            }
        )
        # 5. Kinship Navigator & Emergency Flex Funds
        streams.append(
            {
                "program": "Title IV-E Kinship Navigator & Emergency Bed/Utility/Childcare Flex Funds",
                "assistance_listing": "93.556 / 93.658 (Title IV-B / IV-E)",
                "estimated_annual_value_usd": 2_400,
                "funding_level": "Federal + State",
                "why_eligible": "Covers upfront beds/cribs, school-of-origin transport (ESSA), childcare subsidy navigation, and respite care.",
                "citation": "Social Security Act §474(a)(7); ESSA §1111(g)(1)(E)",
            }
        )
        checklist = [
            {"window": "Days 1–7", "action": f"Apply for TANF Child-Only Non-Needy Relative Grant in {state_info['state_name']} (bring kinship placement verification; caregiver income is excluded)."},
            {"window": "Days 1–14", "action": "Activate Medicaid EPSDT enrollment & request rapid trauma/behavioral screening (30–60 day Wyatt B. standard in OR) plus ESSA School-of-Origin transportation."},
            {"window": "Days 15–45", "action": "Connect with local Kinship Navigator Hub to trigger simplified 2023 kinship-specific licensing and FFPSA in-home support (TF-CBT / PCIT / Homebuilders)."},
            {"window": "Months 2–6", "action": "Convert to Title IV-E Kinship Maintenance stipend and evaluate permanent KinGAP (93.090) subsidy + categorical Medicaid."},
        ]
        avoided_crisis_cost = 118_000 * num_kids
    else:
        # Persona 2: Aging-Out Youth (Ages 16-26)
        # 1. Extended Foster Care (Ages 18-21)
        efc_annual = 11_400
        streams.append(
            {
                "program": f"{state_info['state_name']} Extended Foster Care / Supervised Independent Living (Ages 18–21)",
                "assistance_listing": "93.658 (Title IV-E Extended Foster Care)",
                "estimated_annual_value_usd": efc_annual,
                "funding_level": "Federal + State",
                "why_eligible": "Monthly direct living stipend (~$950/mo) through age 21 while enrolled in education, working 80+ hrs/mo, or excused for health/behavioral needs.",
                "citation": "42 U.S.C. §675(8)(B)" + ("; ORS 418.330" if st_code == "OR" else ""),
            }
        )
        # 2. HUD FYI Housing Voucher
        if housing_risk or "housing" in need_set:
            streams.append(
                {
                    "program": "HUD Foster Youth to Independence (FYI) Housing Voucher (36–60 Months)",
                    "assistance_listing": "14.871 (HUD Housing Choice Voucher — FYI)",
                    "estimated_annual_value_usd": 14_400,
                    "funding_level": "100% Federal (HUD via local PHA)",
                    "why_eligible": "On-demand voucher requested by local Public Housing Authority + child welfare agency for youth ages 18–24 exiting foster care at risk of homelessness.",
                    "citation": "HUD Notice PIH 2023-04",
                }
            )
        # 3. Chafee Independence Flex Funds
        streams.append(
            {
                "program": "John H. Chafee Independence Transition & Housing Deposit Funds",
                "assistance_listing": "93.674 (HHS Chafee)",
                "estimated_annual_value_usd": 3_500,
                "funding_level": "Federal (80%) + State (20%)",
                "why_eligible": "Covers security deposits, first/last month rent, basic furniture, driver's license/transit, and emergency utility stabilization (up to 30% room & board).",
                "citation": "42 U.S.C. §677",
            }
        )
        # 4. ETV + Pell + State Foster Tuition Waiver
        if attending_college_or_training or "college" in need_set or "education" in need_set:
            streams.append(
                {
                    "program": "Chafee Education & Training Voucher (ETV) + Federal Pell Grant + State Foster Tuition Waiver",
                    "assistance_listing": "93.599 (ETV $5,000/yr) + Federal Pell ($7,395 max)",
                    "estimated_annual_value_usd": 12_395,
                    "funding_level": "Federal + State Higher Ed",
                    "why_eligible": "Stacks $5,000/yr ETV (up to 5 yrs through age 26) + Pell Grant + state public college tuition waiver; covers tuition, laptop, books, and student housing.",
                    "citation": "42 U.S.C. §677(i)" + ("; ORS 350.300 (OR Tuition Waiver)" if st_code == "OR" else ""),
                }
            )
        # 5. ACA Medicaid-to-26
        streams.append(
            {
                "program": "ACA Medicaid Coverage to Age 26 (Zero Income Limit + Cross-State Portable)",
                "assistance_listing": "93.778 (Medicaid Former Foster Youth)",
                "estimated_annual_value_usd": 6_200,
                "funding_level": "Federal + State Entitlement",
                "why_eligible": "Guaranteed free comprehensive health, dental, prescription, and trauma/mental-health coverage through age 26 regardless of earnings or moving states.",
                "citation": "42 U.S.C. §1396a(a)(10)(A)(i)(IX); SUPPORT Act §1002",
            }
        )
        checklist = [
            {"window": "90–180 Days Pre-Exit", "action": "Lock in Extended Foster Care election (to age 21) and retrieve vital records packet (certified birth certificate, SSN card, state ID, health/IEP summary)."},
            {"window": "60–90 Days Pre-Exit", "action": f"Trigger joint Child Welfare -> Public Housing Authority referral in {resolved_county} for an on-demand HUD FYI voucher paired with Chafee deposit flex funds."},
            {"window": "30–60 Days Pre-Exit", "action": "Confirm continuous ACA Medicaid-to-26 enrollment (verify Former Foster Youth aid code so no income redetermination drops coverage)."},
            {"window": "Enrollment / Launch", "action": "File FAFSA (independent student status — zero parent income required) + ETV ($5,000/yr) + state Foster Tuition Waiver."},
        ]
        avoided_crisis_cost = 68_000  # Est. annual public cost of youth homelessness + ER + behavioral crisis

    total_unlocked = sum(s["estimated_annual_value_usd"] for s in streams)

    return {
        "persona": persona_key,
        "state_code": st_code,
        "state_name": state_info["state_name"],
        "county_name": resolved_county,
        "child_ages": ages,
        "total_annual_funding_unlocked_usd": total_unlocked,
        "estimated_crisis_cost_avoided_usd": avoided_crisis_cost,
        "braided_funding_streams": streams,
        "action_checklist": checklist,
        "nearest_gis_providers": providers,
        "county_context": matched_county,
    }
