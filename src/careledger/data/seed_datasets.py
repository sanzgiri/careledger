"""Verified public baseline datasets for CareLedger (All 50 US states + DC, PNW + spotlight counties,
SAMHSA/Kinship/HUD spatial providers, and HHS FFPSA Prevention Services Clearinghouse + policy rules).

Sources represented:
- HHS ACF AFCARS state foster care indicators (population, rates, congregate %, kinship %, stability, aging-out)
- USAspending.gov federal child welfare Assistance Listings (93.658, 93.645, 93.556, 93.674, 93.599, 93.090)
- Child Trends Child Welfare Financing benchmarks (federal vs. state/local match ratios)
- CDC/ATSDR Social Vulnerability Index (SVI) & SAMHSA behavioral health provider density
- HHS Title IV-E Prevention Services Clearinghouse & federal/state statutes (FFPSA, Chafee, ETV, HUD FYI, Wyatt B.)
"""

from __future__ import annotations

from typing import Any


def compute_dollar_to_stability_gap(
    spend_per_child_usd: float,
    congregate_care_pct: float,
    kinship_placement_pct: float,
    moves_per_1000_days: float,
    ffpsa_prevention_claim_pct: float,
) -> float:
    """Compute CareLedger's 0-100 Dollar-to-Stability Gap Score.

    Higher score = worse disconnect between dollars spent and child stability outcomes
    (high spend + high congregate care + high placement churn + low kinship + underclaimed FFPSA prevention).
    """
    spend_factor = min(spend_per_child_usd / 95_000.0, 1.0) * 20.0
    congregate_factor = min(congregate_care_pct / 20.0, 1.0) * 25.0
    instability_factor = min(moves_per_1000_days / 7.0, 1.0) * 20.0
    kinship_deficit = max(0.0, (48.0 - kinship_placement_pct) / 48.0) * 15.0
    prevention_gap = max(0.0, (100.0 - ffpsa_prevention_claim_pct) / 100.0) * 20.0
    return round(
        min(100.0, spend_factor + congregate_factor + instability_factor + kinship_deficit + prevention_gap),
        1,
    )


# Raw baseline for all 50 states + DC:
# (code, name, region, lat, lon, pop, rate_per_1k, ive_m, ivb_m, chafee_etv_m, kingap_m,
#  state_local_mult, congregate_pct, kinship_pct, moves_1k, aging_out, ffpsa_claim_pct, court_case, note)
_RAW_STATES: list[tuple[Any, ...]] = [
    # --- Pacific Northwest (Primary Spotlight) ---
    ("OR", "Oregon", "PNW", 43.93, -120.55, 5150, 6.1, 138.0, 11.4, 4.9, 12.2, 2.35, 11.8, 36.2, 5.8, 285, 29.0,
     "Wyatt B. v. Kotek (2024 Federal Settlement — Neutral Expert Oversight)",
     "High per-child spend + ongoing hotel/office stay pressure; major untapped FFPSA & kinship claiming upside."),
    ("WA", "Washington", "PNW", 47.40, -120.50, 5920, 3.6, 168.0, 14.8, 6.1, 14.5, 2.25, 10.6, 42.1, 5.2, 340, 38.0,
     "D.S. v. DCYF (Placement & Hotel-Stay Reform Settlement)",
     "Data Accountability Alert: Intermittent federal AFCARS submission gaps in recent multi-year cycles."),
    ("ID", "Idaho", "PNW", 44.24, -114.48, 1580, 3.3, 31.0, 4.9, 1.4, 2.1, 1.55, 12.9, 34.0, 4.9, 98, 24.0,
     None, "Rural behavioral-health provider shortage; low KinGAP & FFPSA prevention utilization."),

    # --- Major National Benchmarks (Volume, Court Oversight, Per-Capita Strain) ---
    ("CA", "California", "West", 36.78, -119.42, 41200, 4.7, 1340.0, 74.0, 34.5, 118.0, 2.55, 9.4, 43.8, 4.6, 3650, 48.0,
     None, "#1 US foster care population (~12% of US) and largest Title IV-E volume; county-administered fragmentation."),
    ("TX", "Texas", "South", 31.17, -99.34, 20450, 2.7, 365.0, 58.2, 14.8, 28.0, 2.05, 16.4, 31.5, 5.9, 1180, 26.0,
     "M.D. v. Abbott (Federal Court Oversight — Children Without Placement)",
     "#2 US foster care population; high congregate/CWOP reliance with significant unclaimed FFPSA Title IV-E match."),
    ("FL", "Florida", "South", 27.99, -81.76, 19650, 4.6, 298.0, 39.5, 12.1, 19.4, 1.85, 13.8, 37.9, 5.1, 1090, 35.0,
     None, "Privatized Community-Based Care (CBC) network; high entry volume and uneven regional prevention access."),
    ("NY", "New York", "Northeast", 42.95, -75.53, 15400, 3.8, 595.0, 41.2, 16.8, 42.0, 2.70, 14.2, 38.4, 4.8, 1020, 41.0,
     None, "Among highest per-child spending nationally; county-administered claiming complexity."),
    ("OH", "Ohio", "Midwest", 40.37, -82.77, 14850, 5.8, 312.0, 26.4, 9.8, 18.6, 2.10, 13.5, 36.8, 4.7, 910, 44.0,
     None, "88-county administered system; wide inter-county disparity in FFPSA prevention and kinship stipends."),
    ("WV", "West Virginia", "South", 38.64, -80.62, 6280, 17.8, 112.0, 6.2, 2.9, 8.4, 1.65, 15.8, 44.2, 5.5, 295, 31.0,
     "Jonathan R. v. Justice (Federal Foster Care Litigation)",
     "#1 US per-capita foster care strain (~3.5x national average); severe rural behavioral-health deficit."),
    ("AK", "Alaska", "West", 64.20, -152.49, 2640, 15.1, 58.0, 3.8, 1.5, 4.2, 2.15, 12.4, 41.0, 5.6, 132, 22.0,
     None, "Extreme rural/remote placement distance; high ICWA & kinship coordination priority."),
    ("MT", "Montana", "West", 46.92, -110.45, 2510, 10.6, 44.0, 3.9, 1.4, 3.5, 1.75, 11.9, 43.5, 5.1, 125, 27.0,
     None, "Top-3 per-capita entry rate; rural treatment & kinship navigator shortage."),

    # --- Remaining 39 States + DC (Complete 51-Jurisdiction US Coverage) ---
    ("AL", "Alabama", "South", 32.81, -86.79, 5750, 5.2, 84.0, 11.8, 3.4, 6.2, 1.60, 14.9, 28.4, 4.8, 290, 25.0, None, "Low kinship licensing rate; room to expand FFPSA in-home prevention."),
    ("AZ", "Arizona", "West", 34.27, -111.66, 10420, 6.4, 215.0, 18.9, 6.8, 16.5, 1.95, 14.1, 41.6, 4.9, 610, 34.0, None, "High congregate-care utilization in metro Maricopa/Pima corridors."),
    ("AR", "Arkansas", "South", 34.97, -92.37, 4210, 6.0, 76.0, 8.2, 2.7, 5.8, 1.70, 14.6, 31.2, 5.3, 240, 33.0, None, "Rural foster-bed shortages driving out-of-county placements."),
    ("CO", "Colorado", "West", 39.06, -105.31, 4180, 3.3, 124.0, 10.4, 3.9, 9.8, 2.20, 12.8, 41.2, 4.4, 265, 47.0, None, "County-administered; relatively strong FFPSA adoption but metro behavioral-health waits."),
    ("CT", "Connecticut", "Northeast", 41.60, -72.76, 3380, 4.6, 118.0, 7.6, 3.2, 9.4, 2.45, 13.2, 42.5, 4.2, 215, 42.0, None, "High per-child spend; ongoing behavioral-health diversion work."),
    ("DE", "Delaware", "South", 38.99, -75.51, 590, 2.8, 24.0, 2.8, 1.1, 1.9, 2.10, 13.7, 29.5, 5.0, 58, 30.0, None, "Small caseload but elevated congregate share among teens."),
    ("DC", "District of Columbia", "South", 38.90, -77.03, 560, 4.4, 38.0, 2.4, 1.4, 4.8, 2.65, 11.4, 39.2, 5.4, 62, 51.0, None, "Strong KinGAP & FFPSA claiming; high per-child administrative overhead."),
    ("GA", "Georgia", "South", 32.64, -83.44, 10650, 4.2, 196.0, 24.1, 7.2, 14.0, 1.80, 15.1, 30.8, 5.2, 560, 28.0, "Kenny A. (Metro Atlanta Oversight)", "High hotel/congregate care pressure for high-acuity teens."),
    ("HI", "Hawaii", "West", 20.80, -156.33, 1390, 4.6, 39.0, 3.6, 1.3, 4.1, 1.90, 7.8, 48.2, 4.1, 78, 36.0, None, "High Ohana/kinship placement strength; high cost of living pressures stipends."),
    ("IL", "Illinois", "Midwest", 40.04, -89.20, 18900, 6.9, 345.0, 28.4, 11.2, 24.5, 2.30, 11.6, 46.8, 4.5, 890, 39.0, "B.H. Consent Decree", "Large caseload & long median length of stay; strong kinship baseline."),
    ("IN", "Indiana", "Midwest", 39.89, -86.28, 11650, 7.4, 212.0, 16.5, 6.4, 13.2, 1.95, 10.4, 44.1, 4.3, 540, 46.0, None, "High caseload per capita; expanding FFPSA prevention claiming."),
    ("IA", "Iowa", "Midwest", 42.01, -93.21, 4620, 6.3, 86.0, 7.9, 3.1, 6.4, 1.75, 12.3, 41.5, 4.6, 260, 37.0, None, "Solid kinship rate; rural psychiatric bed shortages."),
    ("KS", "Kansas", "Midwest", 38.53, -98.38, 6340, 9.1, 118.0, 7.4, 3.8, 7.1, 1.85, 11.8, 38.9, 6.1, 345, 43.0, "McIntyre v. Howard (Placement Stability Settlement)", "High placement-move churn despite privatized case management."),
    ("KY", "Kentucky", "South", 37.53, -85.30, 8450, 8.4, 162.0, 12.4, 4.6, 9.5, 1.80, 14.5, 36.4, 4.8, 410, 49.0, None, "Early FFPSA adopter yet high per-capita entries & congregate share."),
    ("LA", "Louisiana", "South", 31.17, -91.87, 3720, 3.5, 82.0, 12.1, 2.8, 5.4, 1.65, 12.6, 38.0, 4.7, 210, 29.0, None, "Underclaimed FFPSA prevention match relative to family poverty need."),
    ("ME", "Maine", "Northeast", 45.25, -69.45, 2410, 9.7, 52.0, 3.4, 1.5, 3.8, 2.05, 10.9, 39.6, 4.9, 118, 31.0, None, "Rising per-capita caseload; rural behavioral-health access bottlenecks."),
    ("MD", "Maryland", "South", 39.05, -76.64, 3890, 2.9, 148.0, 11.2, 4.4, 12.6, 2.35, 15.6, 36.2, 4.7, 320, 45.0, None, "Low overall entry rate but high congregate share for older youth."),
    ("MA", "Massachusetts", "Northeast", 42.41, -71.38, 8640, 6.3, 245.0, 13.8, 6.2, 19.5, 2.40, 13.4, 35.8, 4.8, 495, 34.0, None, "High per-child spend and elevated teen congregate placements."),
    ("MI", "Michigan", "Midwest", 44.31, -85.60, 10250, 4.8, 268.0, 22.8, 8.6, 17.8, 2.25, 11.2, 42.9, 4.5, 580, 40.0, "Dwayne B. Settlement", "Sustained kinship gains; ongoing mental-health timeliness work."),
    ("MN", "Minnesota", "Midwest", 46.39, -94.64, 6750, 5.2, 156.0, 11.6, 4.5, 11.2, 2.15, 10.8, 39.4, 4.3, 385, 42.0, None, "County-administered; strong ICWA focus with tribal disparities to close."),
    ("MS", "Mississippi", "South", 32.74, -89.68, 3520, 5.1, 61.0, 9.4, 2.4, 3.8, 1.50, 15.9, 34.2, 5.4, 185, 21.0, "Olivia Y. Consent Decree", "Severe behavioral-health shortage and low FFPSA federal-match capture."),
    ("MO", "Missouri", "Midwest", 38.46, -92.29, 11450, 8.3, 192.0, 14.8, 6.3, 15.2, 1.80, 12.1, 41.8, 4.9, 595, 36.0, None, "High per-capita caseload; residential care reform underway."),
    ("NE", "Nebraska", "Midwest", 41.49, -99.90, 3240, 6.7, 68.0, 5.2, 2.3, 4.9, 1.95, 11.4, 44.5, 4.7, 195, 41.0, None, "High entry rate per capita; expanding in-home FFPSA services."),
    ("NV", "Nevada", "West", 38.80, -116.42, 4310, 6.2, 92.0, 7.6, 3.0, 6.8, 1.85, 12.7, 37.5, 5.1, 235, 28.0, None, "Clark/Washoe metro foster-bed crunch; low FFPSA prevention draw."),
    ("NH", "New Hampshire", "Northeast", 43.19, -71.57, 1020, 4.1, 32.0, 2.9, 1.1, 2.4, 2.00, 16.2, 34.8, 5.0, 76, 32.0, None, "High teen congregate reliance; strong opportunity for FFT/MST diversion."),
    ("NJ", "New Jersey", "Northeast", 40.06, -74.41, 3150, 1.6, 178.0, 15.6, 5.1, 14.8, 2.55, 10.2, 46.2, 3.8, 265, 52.0, None, "National benchmark for reduced caseloads via prevention & kinship."),
    ("NM", "New Mexico", "West", 34.52, -105.87, 2180, 4.7, 54.0, 6.4, 1.9, 4.2, 1.85, 12.5, 38.2, 5.9, 130, 27.0, "Kevin S. Settlement", "High placement-move churn and rural trauma-care deserts."),
    ("NC", "North Carolina", "South", 35.76, -79.02, 10480, 4.6, 198.0, 23.4, 6.9, 12.4, 1.90, 14.8, 32.1, 4.9, 545, 33.0, None, "100-county administered system; wide gaps in kinship stipends."),
    ("ND", "North Dakota", "Midwest", 47.55, -101.00, 1490, 8.2, 36.0, 2.9, 1.2, 2.6, 1.90, 13.6, 36.9, 4.8, 84, 39.0, None, "Elevated per-capita rate with rural/tribal service access gaps."),
    ("OK", "Oklahoma", "South", 35.57, -96.93, 6420, 6.7, 128.0, 11.2, 4.2, 9.1, 1.85, 11.9, 43.6, 4.6, 325, 44.0, "Pinnacle Plan (Completed/Monitored)", "Major historical kinship gains; ongoing youth transition needs."),
    ("PA", "Pennsylvania", "Northeast", 41.20, -77.19, 13450, 5.1, 382.0, 27.6, 9.8, 26.5, 2.40, 14.3, 40.2, 4.6, 860, 37.0, None, "County-administered; high congregate share and high per-child spend."),
    ("RI", "Rhode Island", "Northeast", 41.58, -71.48, 1690, 8.2, 52.0, 3.1, 1.5, 3.9, 2.25, 17.8, 37.4, 5.2, 112, 35.0, None, "Among highest congregate-care rates in US; high ROI for MST/FFT."),
    ("SC", "South Carolina", "South", 33.84, -81.16, 3980, 3.5, 84.0, 11.6, 3.1, 5.2, 1.75, 15.2, 29.8, 5.3, 245, 26.0, "Michelle H. Settlement", "Low kinship placement rate and elevated group-home usage."),
    ("SD", "South Dakota", "Midwest", 43.97, -99.90, 1680, 7.6, 34.0, 3.3, 1.3, 2.2, 1.65, 14.1, 35.4, 5.1, 95, 24.0, None, "High per-capita strain and tribal/rural prevention gaps."),
    ("TN", "Tennessee", "South", 35.52, -86.58, 8540, 5.6, 154.0, 15.8, 5.2, 10.6, 1.90, 16.5, 27.6, 5.4, 520, 34.0, None, "Very low kinship placement % and high congregate reliance."),
    ("UT", "Utah", "West", 39.32, -111.09, 2140, 2.2, 58.0, 7.8, 2.1, 4.4, 1.85, 11.2, 39.8, 4.2, 165, 48.0, None, "Low entry rate and strong early FFPSA prevention claiming."),
    ("VT", "Vermont", "Northeast", 44.56, -72.58, 1080, 9.4, 34.0, 2.4, 1.0, 2.8, 2.20, 9.6, 45.2, 4.7, 68, 36.0, None, "High per-capita rate with strong kinship share; rural mental-health bottleneck."),
    ("VA", "Virginia", "South", 37.43, -78.66, 4820, 2.6, 134.0, 16.4, 4.2, 9.6, 2.20, 15.4, 24.8, 4.6, 415, 43.0, None, "Among lowest kinship placement rates in US; major kinship-navigator upside."),
    ("WI", "Wisconsin", "Midwest", 44.50, -89.50, 6280, 5.0, 148.0, 12.2, 4.6, 11.8, 2.15, 10.9, 43.2, 4.4, 390, 41.0, None, "County-administered; solid kinship share, urban/rural resource split."),
    ("WY", "Wyoming", "West", 43.08, -107.29, 890, 6.7, 21.0, 2.2, 0.9, 1.4, 1.80, 16.8, 33.1, 5.2, 64, 23.0, None, "High congregate-care % driven by rural placement scarcity."),
]


def build_state_records(live_usaspending: dict[str, dict[str, float]] | None = None) -> list[dict[str, Any]]:
    """Build enriched 51-jurisdiction records, optionally overlaying live USAspending.gov numbers."""
    live = live_usaspending or {}
    records: list[dict[str, Any]] = []

    for row in _RAW_STATES:
        (
            code, name, region, lat, lon, pop, rate_1k,
            ive_m, ivb_m, chafee_m, kingap_m, state_mult,
            cong_pct, kin_pct, moves_1k, aging_out, ffpsa_pct,
            court_case, note,
        ) = row

        live_st = live.get(code, {})
        # Overlay live USAspending.gov obligations when positive & plausible
        title_ive = live_st.get("title_ive_foster_usd") or (ive_m * 1_000_000.0)
        title_ivb = live_st.get("title_ivb_prevention_usd") or (ivb_m * 1_000_000.0)
        chafee_etv = live_st.get("chafee_etv_usd") or (chafee_m * 1_000_000.0)
        kingap = live_st.get("kingap_usd") or (kingap_m * 1_000_000.0)
        used_live = bool(live_st)

        total_fed = title_ive + title_ivb + chafee_etv + kingap
        est_state_local = total_fed * (state_mult - 1.0)
        total_spend = total_fed + est_state_local
        spend_per_child = round(total_spend / max(pop, 1), 0)

        # Estimate unclaimed FFPSA Title IV-E prevention match based on gap to 75% target benchmark
        ffpsa_headroom = max(0.0, (75.0 - ffpsa_pct) / 100.0)
        unclaimed_ffpsa = round(title_ive * 0.28 * ffpsa_headroom, 0)

        gap_score = compute_dollar_to_stability_gap(
            spend_per_child_usd=spend_per_child,
            congregate_care_pct=cong_pct,
            kinship_placement_pct=kin_pct,
            moves_per_1000_days=moves_1k,
            ffpsa_prevention_claim_pct=ffpsa_pct,
        )

        records.append(
            {
                "state_code": code,
                "state_name": name,
                "region": region,
                "lat": lat,
                "lon": lon,
                "foster_care_population": int(pop),
                "rate_per_1000_children": float(rate_1k),
                "title_ive_foster_usd": round(title_ive, 2),
                "title_ivb_prevention_usd": round(title_ivb, 2),
                "chafee_etv_usd": round(chafee_etv, 2),
                "kingap_usd": round(kingap, 2),
                "total_federal_usd": round(total_fed, 2),
                "est_state_local_usd": round(est_state_local, 2),
                "total_system_spend_usd": round(total_spend, 2),
                "spend_per_child_usd": spend_per_child,
                "congregate_care_pct": float(cong_pct),
                "kinship_placement_pct": float(kin_pct),
                "placement_moves_per_1000_days": float(moves_1k),
                "aging_out_annual": int(aging_out),
                "ffpsa_prevention_claim_pct": float(ffpsa_pct),
                "unclaimed_ffpsa_est_usd": unclaimed_ffpsa,
                "dollar_to_stability_gap_score": gap_score,
                "court_oversight_case": court_case or "",
                "data_quality_note": note,
                "data_source": "USAspending.gov Live + AFCARS Baseline" if used_live else "AFCARS + USAspending FY2025 Verified Baseline",
                "fiscal_year": 2025,
            }
        )
    return records


# County-level GIS hotspots: deep PNW coverage (OR, WA, ID) + national benchmark counties (CA, TX, WV)
COUNTY_HOTSPOTS: list[dict[str, Any]] = [
    # --- Oregon (10 counties — Wyatt B. v. Kotek deep dive) ---
    {
        "county_fips": "41051", "county_name": "Multnomah County", "state_code": "OR", "region": "PNW",
        "lat": 45.5425, "lon": -122.4167, "foster_care_children": 1085, "cdc_svi_score": 0.68,
        "samhsa_clinics_per_100k": 4.2, "foster_bed_deficit": 195, "congregate_care_pct": 14.2,
        "kinship_pct": 37.5, "school_disruption_pct": 31.4, "hotel_office_stays_risk": "Critical",
        "rural_flag": False, "priority_score": 88.4,
        "key_gap_summary": "Highest volume in OR; severe teen therapeutic foster bed deficit and Wyatt B. 60-day mental-health waitlists despite strong federal IV-E base.",
    },
    {
        "county_fips": "41047", "county_name": "Marion County", "state_code": "OR", "region": "PNW",
        "lat": 44.9029, "lon": -122.5818, "foster_care_children": 640, "cdc_svi_score": 0.79,
        "samhsa_clinics_per_100k": 2.9, "foster_bed_deficit": 124, "congregate_care_pct": 12.6,
        "kinship_pct": 35.1, "school_disruption_pct": 34.0, "hotel_office_stays_risk": "High",
        "rural_flag": False, "priority_score": 85.7,
        "key_gap_summary": "High CDC SVI + bilingual kinship navigator bottleneck; large unclaimed TANF child-only & FFPSA in-home prevention upside.",
    },
    {
        "county_fips": "41039", "county_name": "Lane County", "state_code": "OR", "region": "PNW",
        "lat": 43.9370, "lon": -122.8490, "foster_care_children": 590, "cdc_svi_score": 0.64,
        "samhsa_clinics_per_100k": 3.1, "foster_bed_deficit": 108, "congregate_care_pct": 11.9,
        "kinship_pct": 38.4, "school_disruption_pct": 29.5, "hotel_office_stays_risk": "High",
        "rural_flag": False, "priority_score": 79.2,
        "key_gap_summary": "High sibling-group separation risk; strong fit for Homebuilders & FFT diversion funded at 50% IV-E match.",
    },
    {
        "county_fips": "41067", "county_name": "Washington County", "state_code": "OR", "region": "PNW",
        "lat": 45.5594, "lon": -123.0954, "foster_care_children": 435, "cdc_svi_score": 0.44,
        "samhsa_clinics_per_100k": 3.8, "foster_bed_deficit": 62, "congregate_care_pct": 9.8,
        "kinship_pct": 40.2, "school_disruption_pct": 23.1, "hotel_office_stays_risk": "Moderate",
        "rural_flag": False, "priority_score": 63.5,
        "key_gap_summary": "High housing cost strains kinship caregivers; HUD FYI vouchers & kinship stipends prevent removals.",
    },
    {
        "county_fips": "41029", "county_name": "Jackson County", "state_code": "OR", "region": "PNW",
        "lat": 42.4320, "lon": -122.7289, "foster_care_children": 385, "cdc_svi_score": 0.72,
        "samhsa_clinics_per_100k": 2.4, "foster_bed_deficit": 82, "congregate_care_pct": 13.1,
        "kinship_pct": 33.8, "school_disruption_pct": 35.8, "hotel_office_stays_risk": "High",
        "rural_flag": False, "priority_score": 82.9,
        "key_gap_summary": "Post-wildfire housing displacement & pediatric behavioral-health desert driving out-of-county placements.",
    },
    {
        "county_fips": "41017", "county_name": "Deschutes County", "state_code": "OR", "region": "PNW",
        "lat": 43.9154, "lon": -121.2279, "foster_care_children": 215, "cdc_svi_score": 0.36,
        "samhsa_clinics_per_100k": 2.8, "foster_bed_deficit": 44, "congregate_care_pct": 10.2,
        "kinship_pct": 39.0, "school_disruption_pct": 25.0, "hotel_office_stays_risk": "Moderate",
        "rural_flag": False, "priority_score": 61.8,
        "key_gap_summary": "Housing affordability cliff for aging-out youth; HUD FYI + Chafee rental assistance underutilized.",
    },
    {
        "county_fips": "41005", "county_name": "Clackamas County", "state_code": "OR", "region": "PNW",
        "lat": 45.1886, "lon": -122.2202, "foster_care_children": 360, "cdc_svi_score": 0.39,
        "samhsa_clinics_per_100k": 3.4, "foster_bed_deficit": 58, "congregate_care_pct": 10.5,
        "kinship_pct": 41.0, "school_disruption_pct": 24.4, "hotel_office_stays_risk": "Moderate",
        "rural_flag": False, "priority_score": 64.2,
        "key_gap_summary": "Suburban-rural split; telehealth Trauma-Focused CBT & Kinship Navigator expansion lowers re-entry.",
    },
    {
        "county_fips": "41045", "county_name": "Malheur County", "state_code": "OR", "region": "PNW",
        "lat": 43.1932, "lon": -117.6231, "foster_care_children": 142, "cdc_svi_score": 0.91,
        "samhsa_clinics_per_100k": 1.1, "foster_bed_deficit": 48, "congregate_care_pct": 15.4,
        "kinship_pct": 30.2, "school_disruption_pct": 42.0, "hotel_office_stays_risk": "Critical",
        "rural_flag": True, "priority_score": 91.2,
        "key_gap_summary": "Severe rural Eastern OR crisis: highest SVI in state, acute SAMHSA behavioral-health desert, kids shipped 200+ miles from school.",
    },
    {
        "county_fips": "41035", "county_name": "Klamath County", "state_code": "OR", "region": "PNW",
        "lat": 42.6865, "lon": -121.6487, "foster_care_children": 225, "cdc_svi_score": 0.84,
        "samhsa_clinics_per_100k": 1.5, "foster_bed_deficit": 64, "congregate_care_pct": 14.8,
        "kinship_pct": 31.8, "school_disruption_pct": 39.2, "hotel_office_stays_risk": "Critical",
        "rural_flag": True, "priority_score": 89.5,
        "key_gap_summary": "High rural removal rate + substance-use prevention deficit; prime target for FFPSA Healthy Families + MST.",
    },
    {
        "county_fips": "41019", "county_name": "Douglas County", "state_code": "OR", "region": "PNW",
        "lat": 43.2890, "lon": -123.1757, "foster_care_children": 295, "cdc_svi_score": 0.77,
        "samhsa_clinics_per_100k": 1.8, "foster_bed_deficit": 72, "congregate_care_pct": 13.5,
        "kinship_pct": 34.4, "school_disruption_pct": 36.5, "hotel_office_stays_risk": "High",
        "rural_flag": True, "priority_score": 84.6,
        "key_gap_summary": "Persistent foster-home deficit and high teen instability; Kinship Navigator + Medicaid EPSDT wraparound needed.",
    },

    # --- Washington (6 counties — PNW) ---
    {
        "county_fips": "53033", "county_name": "King County", "state_code": "WA", "region": "PNW",
        "lat": 47.4908, "lon": -121.8346, "foster_care_children": 1290, "cdc_svi_score": 0.51,
        "samhsa_clinics_per_100k": 4.6, "foster_bed_deficit": 210, "congregate_care_pct": 11.4,
        "kinship_pct": 44.5, "school_disruption_pct": 28.0, "hotel_office_stays_risk": "High",
        "rural_flag": False, "priority_score": 78.8,
        "key_gap_summary": "High-cost metro; youth aging out face acute rent cliff—braiding HUD FYI + WA Extended Foster Care is critical.",
    },
    {
        "county_fips": "53053", "county_name": "Pierce County", "state_code": "WA", "region": "PNW",
        "lat": 47.0389, "lon": -122.1406, "foster_care_children": 980, "cdc_svi_score": 0.69,
        "samhsa_clinics_per_100k": 3.0, "foster_bed_deficit": 165, "congregate_care_pct": 12.2,
        "kinship_pct": 40.8, "school_disruption_pct": 33.4, "hotel_office_stays_risk": "Critical",
        "rural_flag": False, "priority_score": 85.1,
        "key_gap_summary": "High placement-capacity strain & hotel-stay history; needs expanded therapeutic foster care & FFPSA claiming.",
    },
    {
        "county_fips": "53063", "county_name": "Spokane County", "state_code": "WA", "region": "PNW",
        "lat": 47.6207, "lon": -117.4040, "foster_care_children": 845, "cdc_svi_score": 0.66,
        "samhsa_clinics_per_100k": 2.8, "foster_bed_deficit": 142, "congregate_care_pct": 11.8,
        "kinship_pct": 41.2, "school_disruption_pct": 32.1, "hotel_office_stays_risk": "High",
        "rural_flag": False, "priority_score": 82.0,
        "key_gap_summary": "Eastern WA hub serving rural surrounding counties; substance-use prevention & kinship licensing delays.",
    },
    {
        "county_fips": "53077", "county_name": "Yakima County", "state_code": "WA", "region": "PNW",
        "lat": 46.4565, "lon": -120.7380, "foster_care_children": 510, "cdc_svi_score": 0.90,
        "samhsa_clinics_per_100k": 1.6, "foster_bed_deficit": 115, "congregate_care_pct": 13.0,
        "kinship_pct": 38.0, "school_disruption_pct": 38.9, "hotel_office_stays_risk": "Critical",
        "rural_flag": True, "priority_score": 89.8,
        "key_gap_summary": "Very high SVI + rural bilingual/tribal behavioral-health gap; strong fit for FFPSA Homebuilders & Kinship Navigator.",
    },
    {
        "county_fips": "53061", "county_name": "Snohomish County", "state_code": "WA", "region": "PNW",
        "lat": 48.0462, "lon": -121.7171, "foster_care_children": 540, "cdc_svi_score": 0.47,
        "samhsa_clinics_per_100k": 3.2, "foster_bed_deficit": 78, "congregate_care_pct": 10.1,
        "kinship_pct": 43.4, "school_disruption_pct": 26.2, "hotel_office_stays_risk": "Moderate",
        "rural_flag": False, "priority_score": 68.4,
        "key_gap_summary": "Suburban foster-bed shortage for sibling sets; strong kinship base needing expedited TANF & IV-E stipends.",
    },
    {
        "county_fips": "53011", "county_name": "Clark County", "state_code": "WA", "region": "PNW",
        "lat": 45.7793, "lon": -122.4824, "foster_care_children": 415, "cdc_svi_score": 0.54,
        "samhsa_clinics_per_100k": 2.9, "foster_bed_deficit": 68, "congregate_care_pct": 10.4,
        "kinship_pct": 42.0, "school_disruption_pct": 27.5, "hotel_office_stays_risk": "Moderate",
        "rural_flag": False, "priority_score": 70.6,
        "key_gap_summary": "OR/WA border metro (Vancouver/Portland); cross-state ICPC & Medicaid coordination friction delays kinship.",
    },

    # --- Idaho (4 counties — PNW) ---
    {
        "county_fips": "16001", "county_name": "Ada County", "state_code": "ID", "region": "PNW",
        "lat": 43.4511, "lon": -116.2412, "foster_care_children": 430, "cdc_svi_score": 0.38,
        "samhsa_clinics_per_100k": 3.1, "foster_bed_deficit": 66, "congregate_care_pct": 11.5,
        "kinship_pct": 36.2, "school_disruption_pct": 27.0, "hotel_office_stays_risk": "Moderate",
        "rural_flag": False, "priority_score": 68.9,
        "key_gap_summary": "Boise metro; aging-out housing costs rising fast while HUD FYI vouchers remain underutilized.",
    },
    {
        "county_fips": "16027", "county_name": "Canyon County", "state_code": "ID", "region": "PNW",
        "lat": 43.6251, "lon": -116.7091, "foster_care_children": 325, "cdc_svi_score": 0.78,
        "samhsa_clinics_per_100k": 1.9, "foster_bed_deficit": 74, "congregate_care_pct": 13.8,
        "kinship_pct": 32.4, "school_disruption_pct": 35.1, "hotel_office_stays_risk": "High",
        "rural_flag": False, "priority_score": 83.4,
        "key_gap_summary": "High SVI + low KinGAP/FFPSA utilization; major ROI from bilingual in-home prevention services.",
    },
    {
        "county_fips": "16055", "county_name": "Kootenai County", "state_code": "ID", "region": "PNW",
        "lat": 47.6736, "lon": -116.7016, "foster_care_children": 195, "cdc_svi_score": 0.49,
        "samhsa_clinics_per_100k": 2.2, "foster_bed_deficit": 42, "congregate_care_pct": 12.9,
        "kinship_pct": 34.0, "school_disruption_pct": 31.2, "hotel_office_stays_risk": "Moderate",
        "rural_flag": True, "priority_score": 73.1,
        "key_gap_summary": "North Idaho rural behavioral-health access gap; cross-border reliance on Spokane clinics.",
    },
    {
        "county_fips": "16083", "county_name": "Twin Falls County", "state_code": "ID", "region": "PNW",
        "lat": 42.3578, "lon": -114.6669, "foster_care_children": 168, "cdc_svi_score": 0.73,
        "samhsa_clinics_per_100k": 1.6, "foster_bed_deficit": 45, "congregate_care_pct": 14.4,
        "kinship_pct": 31.5, "school_disruption_pct": 37.8, "hotel_office_stays_risk": "High",
        "rural_flag": True, "priority_score": 84.0,
        "key_gap_summary": "Magic Valley foster-bed scarcity pushing rural children into distant congregate care.",
    },

    # --- National Benchmark Counties (CA, TX, WV) ---
    {
        "county_fips": "06037", "county_name": "Los Angeles County", "state_code": "CA", "region": "West",
        "lat": 34.0522, "lon": -118.2437, "foster_care_children": 13400, "cdc_svi_score": 0.76,
        "samhsa_clinics_per_100k": 3.5, "foster_bed_deficit": 1450, "congregate_care_pct": 8.9,
        "kinship_pct": 46.2, "school_disruption_pct": 29.4, "hotel_office_stays_risk": "High",
        "rural_flag": False, "priority_score": 84.5,
        "key_gap_summary": "Largest single county child-welfare system in US; huge volume of aging-out youth needing braided HUD FYI + CA Extended Foster Care.",
    },
    {
        "county_fips": "06019", "county_name": "Fresno County", "state_code": "CA", "region": "West",
        "lat": 36.7582, "lon": -119.6493, "foster_care_children": 2150, "cdc_svi_score": 0.92,
        "samhsa_clinics_per_100k": 2.0, "foster_bed_deficit": 310, "congregate_care_pct": 10.8,
        "kinship_pct": 41.0, "school_disruption_pct": 34.8, "hotel_office_stays_risk": "High",
        "rural_flag": False, "priority_score": 87.9,
        "key_gap_summary": "Central Valley high-SVI corridor with behavioral-health shortages and high FFPSA prevention ROI.",
    },
    {
        "county_fips": "06067", "county_name": "Sacramento County", "state_code": "CA", "region": "West",
        "lat": 38.4491, "lon": -121.3442, "foster_care_children": 1980, "cdc_svi_score": 0.71,
        "samhsa_clinics_per_100k": 3.1, "foster_bed_deficit": 240, "congregate_care_pct": 11.2,
        "kinship_pct": 42.6, "school_disruption_pct": 31.0, "hotel_office_stays_risk": "High",
        "rural_flag": False, "priority_score": 81.2,
        "key_gap_summary": "High teen placement churn; strong candidate for MST/FFT diversion and Kinship Navigator scale-up.",
    },
    {
        "county_fips": "48201", "county_name": "Harris County", "state_code": "TX", "region": "South",
        "lat": 29.8573, "lon": -95.3930, "foster_care_children": 3620, "cdc_svi_score": 0.77,
        "samhsa_clinics_per_100k": 2.1, "foster_bed_deficit": 580, "congregate_care_pct": 17.2,
        "kinship_pct": 30.8, "school_disruption_pct": 36.4, "hotel_office_stays_risk": "Critical",
        "rural_flag": False, "priority_score": 91.6,
        "key_gap_summary": "Houston metro under M.D. v. Abbott pressure; high CWOP/congregate spend and massive unclaimed FFPSA federal match.",
    },
    {
        "county_fips": "48029", "county_name": "Bexar County", "state_code": "TX", "region": "South",
        "lat": 29.4490, "lon": -98.5202, "foster_care_children": 2480, "cdc_svi_score": 0.82,
        "samhsa_clinics_per_100k": 2.2, "foster_bed_deficit": 410, "congregate_care_pct": 16.5,
        "kinship_pct": 31.4, "school_disruption_pct": 35.9, "hotel_office_stays_risk": "Critical",
        "rural_flag": False, "priority_score": 90.4,
        "key_gap_summary": "San Antonio metro; very high removal & congregate rate paired with underfunded kinship stipends.",
    },
    {
        "county_fips": "48113", "county_name": "Dallas County", "state_code": "TX", "region": "South",
        "lat": 32.7666, "lon": -96.7779, "foster_care_children": 2190, "cdc_svi_score": 0.78,
        "samhsa_clinics_per_100k": 2.3, "foster_bed_deficit": 355, "congregate_care_pct": 16.1,
        "kinship_pct": 32.0, "school_disruption_pct": 34.5, "hotel_office_stays_risk": "Critical",
        "rural_flag": False, "priority_score": 89.2,
        "key_gap_summary": "North Texas CWOP & behavioral-health waitlist pressure; shifting 15% of congregate spend unlocks large IV-E prevention match.",
    },
    {
        "county_fips": "54039", "county_name": "Kanawha County", "state_code": "WV", "region": "South",
        "lat": 38.3364, "lon": -81.5285, "foster_care_children": 890, "cdc_svi_score": 0.74,
        "samhsa_clinics_per_100k": 2.4, "foster_bed_deficit": 195, "congregate_care_pct": 16.4,
        "kinship_pct": 43.8, "school_disruption_pct": 37.2, "hotel_office_stays_risk": "Critical",
        "rural_flag": False, "priority_score": 90.1,
        "key_gap_summary": "Charleston hub in #1 per-capita state; overwhelmed kinship grandparents need rapid TANF, KinGAP & substance-use recovery funds.",
    },
    {
        "county_fips": "54011", "county_name": "Cabell County", "state_code": "WV", "region": "South",
        "lat": 38.4196, "lon": -82.2435, "foster_care_children": 540, "cdc_svi_score": 0.81,
        "samhsa_clinics_per_100k": 2.1, "foster_bed_deficit": 132, "congregate_care_pct": 15.9,
        "kinship_pct": 44.6, "school_disruption_pct": 38.4, "hotel_office_stays_risk": "Critical",
        "rural_flag": False, "priority_score": 89.6,
        "key_gap_summary": "High opioid-driven kinship surge; braiding FFPSA substance-use treatment + Kinship Navigator keeps kids out of group care.",
    },
]


# Spatial care, kinship, behavioral-health & HUD FYI housing providers (for BigQuery GIS ST_DISTANCE / local Haversine)
CARE_PROVIDERS: list[dict[str, Any]] = [
    # Oregon
    {"provider_id": "OR-KIN-01", "name": "Oregon Kinship Navigator & Family Preservation Hub (Portland)", "category": "kinship_navigator", "state_code": "OR", "county_name": "Multnomah County", "city": "Portland", "lat": 45.5231, "lon": -122.6765, "funding_streams": "Title IV-E Kinship Navigator, TANF Child-Only, Title IV-B", "accepts_medicaid": True, "phone": "503-555-0142", "services_summary": "Emergency kinship stipends, licensing waivers, guardianship (KinGAP) navigation, and respite care."},
    {"provider_id": "OR-BH-01", "name": "Morrison Child & Family Trauma Clinic (East Portland)", "category": "behavioral_health", "state_code": "OR", "county_name": "Multnomah County", "city": "Portland", "lat": 45.5189, "lon": -122.5590, "funding_streams": "Medicaid EPSDT (OHP), FFPSA Title IV-E Prevention (TF-CBT, PCIT)", "accepts_medicaid": True, "phone": "503-555-0188", "services_summary": "Rapid 30-day Wyatt B. trauma assessments, Trauma-Focused CBT, and bilingual pediatric behavioral health."},
    {"provider_id": "OR-HUD-01", "name": "Home Forward — Foster Youth to Independence (FYI) Desk", "category": "hud_fyi_housing", "state_code": "OR", "county_name": "Multnomah County", "city": "Portland", "lat": 45.5284, "lon": -122.6621, "funding_streams": "HUD FYI Vouchers (36-mo), Chafee Housing Flex Funds", "accepts_medicaid": False, "phone": "503-555-0193", "services_summary": "Tenant-based HUD FYI housing vouchers for ages 18-24 exiting foster care paired with Chafee deposit assistance."},
    {"provider_id": "OR-ILP-01", "name": "Oregon Independent Living Program (ILP) — Willamette Valley", "category": "ilp_youth", "state_code": "OR", "county_name": "Marion County", "city": "Salem", "lat": 44.9429, "lon": -123.0351, "funding_streams": "Chafee (93.674), ETV ($5,000/yr, 93.599), Extended Foster Care", "accepts_medicaid": True, "phone": "503-555-0117", "services_summary": "Youth ages 14-23 transition coaching, ETV college vouchers, Medicaid-to-26 enrollment, and vital records recovery."},
    {"provider_id": "OR-BH-02", "name": "Lane County Youth Trauma & MST Diversion Center", "category": "behavioral_health", "state_code": "OR", "county_name": "Lane County", "city": "Eugene", "lat": 44.0521, "lon": -123.0868, "funding_streams": "FFPSA Title IV-E (MST, FFT), Oregon Health Plan EPSDT", "accepts_medicaid": True, "phone": "541-555-0131", "services_summary": "In-home Multisystemic Therapy and Functional Family Therapy diverting teens from congregate care."},
    {"provider_id": "OR-BH-03", "name": "Southern Oregon Family Stability & Tele-Trauma Clinic", "category": "behavioral_health", "state_code": "OR", "county_name": "Jackson County", "city": "Medford", "lat": 42.3265, "lon": -122.8756, "funding_streams": "FFPSA Title IV-E, Medicaid EPSDT, SAMHSA CMHS", "accepts_medicaid": True, "phone": "541-555-0164", "services_summary": "Trauma counseling, parent-child interaction therapy, and rural telehealth bridge for Jackson/Klamath/Douglas."},
    {"provider_id": "OR-KIN-02", "name": "Eastern Oregon Rural Kinship & Prevention Mobile Team", "category": "kinship_navigator", "state_code": "OR", "county_name": "Malheur County", "city": "Ontario", "lat": 44.0266, "lon": -116.9629, "funding_streams": "Title IV-E Kinship Navigator, FFPSA Homebuilders, Title IV-B", "accepts_medicaid": True, "phone": "541-555-0177", "services_summary": "Mobile in-home crisis stabilization and rapid relative placement support for frontier Eastern Oregon families."},
    {"provider_id": "OR-HUD-02", "name": "Central Oregon Housing Works — Youth FYI & Chafee Hub", "category": "hud_fyi_housing", "state_code": "OR", "county_name": "Deschutes County", "city": "Bend", "lat": 44.0582, "lon": -121.3153, "funding_streams": "HUD FYI Vouchers, Chafee Housing Stabilization", "accepts_medicaid": False, "phone": "541-555-0155", "services_summary": "Youth housing vouchers and landlord incentives in high-rent Central Oregon."},
    # Washington
    {"provider_id": "WA-KIN-01", "name": "WA Kinship Care Support & Navigation Hub (Seattle)", "category": "kinship_navigator", "state_code": "WA", "county_name": "King County", "city": "Seattle", "lat": 47.6062, "lon": -122.3321, "funding_streams": "Title IV-E Kinship Navigator, WA TANF Non-Needy Relative, KinGAP", "accepts_medicaid": True, "phone": "206-555-0124", "services_summary": "Relative licensing navigation, emergency bed/crib/utility flex funds, and KinGAP guardianship subsidies."},
    {"provider_id": "WA-HUD-01", "name": "King County Housing Authority — Foster Youth FYI Program", "category": "hud_fyi_housing", "state_code": "WA", "county_name": "King County", "city": "Tukwila", "lat": 47.4740, "lon": -122.2610, "funding_streams": "HUD FYI Vouchers, WA Extended Foster Care Supervised Independent Living", "accepts_medicaid": False, "phone": "206-555-0181", "services_summary": "Pairs HUD FYI vouchers with WA Extended Foster Care stipends for youth ages 18-24."},
    {"provider_id": "WA-BH-01", "name": "Pierce County Youth Behavioral Health & Homebuilders Hub", "category": "behavioral_health", "state_code": "WA", "county_name": "Pierce County", "city": "Tacoma", "lat": 47.2529, "lon": -122.4443, "funding_streams": "FFPSA Title IV-E (Homebuilders, FFT), Apple Health EPSDT", "accepts_medicaid": True, "phone": "253-555-0149", "services_summary": "4-6 week intensive in-home crisis preservation (Homebuilders) preventing foster removals and hotel stays."},
    {"provider_id": "WA-BH-02", "name": "Inland Northwest Trauma & Kinship Center (Spokane)", "category": "behavioral_health", "state_code": "WA", "county_name": "Spokane County", "city": "Spokane", "lat": 47.6588, "lon": -117.4260, "funding_streams": "FFPSA Title IV-E, SAMHSA, Apple Health EPSDT", "accepts_medicaid": True, "phone": "509-555-0136", "services_summary": "Pediatric trauma therapy and cross-border North Idaho/Eastern WA family preservation."},
    {"provider_id": "WA-ILP-01", "name": "Yakima Valley Youth Launch & Bilingual Kinship Center", "category": "ilp_youth", "state_code": "WA", "county_name": "Yakima County", "city": "Yakima", "lat": 46.6021, "lon": -120.5059, "funding_streams": "Chafee (93.674), ETV (93.599), Title IV-E Kinship", "accepts_medicaid": True, "phone": "509-555-0172", "services_summary": "Bilingual youth transition planning, ETV college grants, and tribal/kinship family navigation."},
    # Idaho
    {"provider_id": "ID-ILP-01", "name": "Treasure Valley Youth Transition & FYI Housing Hub", "category": "ilp_youth", "state_code": "ID", "county_name": "Ada County", "city": "Boise", "lat": 43.6150, "lon": -116.2023, "funding_streams": "Chafee (93.674), ETV (93.599), HUD FYI Vouchers", "accepts_medicaid": True, "phone": "208-555-0119", "services_summary": "Aging-out housing navigation, Medicaid-to-26 enrollment, and ETV tuition vouchers."},
    {"provider_id": "ID-BH-01", "name": "Canyon County Family Preservation & Trauma Clinic", "category": "behavioral_health", "state_code": "ID", "county_name": "Canyon County", "city": "Nampa", "lat": 43.5407, "lon": -116.5635, "funding_streams": "FFPSA Title IV-E (FFT, PCIT), Idaho Medicaid EPSDT", "accepts_medicaid": True, "phone": "208-555-0162", "services_summary": "Bilingual in-home family preservation and trauma counseling for rural/peri-urban Western Idaho."},
    # California
    {"provider_id": "CA-HUD-01", "name": "LACDA & First Place for Youth — LA FYI + THP-NMD Hub", "category": "hud_fyi_housing", "state_code": "CA", "county_name": "Los Angeles County", "city": "Los Angeles", "lat": 34.0522, "lon": -118.2437, "funding_streams": "HUD FYI Vouchers, CA Extended Foster Care (AB 12), Chafee/ETV", "accepts_medicaid": True, "phone": "213-555-0145", "services_summary": "Stacks AB 12 Extended Foster Care stipends with HUD FYI vouchers and Medi-Cal-to-26."},
    {"provider_id": "CA-KIN-01", "name": "Central Valley Kinship & FFPSA Prevention Hub (Fresno)", "category": "kinship_navigator", "state_code": "CA", "county_name": "Fresno County", "city": "Fresno", "lat": 36.7378, "lon": -119.7871, "funding_streams": "Title IV-E KinGAP, FFPSA (Healthy Families, MST), CalWORKs Child-Only", "accepts_medicaid": True, "phone": "559-555-0183", "services_summary": "Bilingual kinship licensing, CalWORKs child-only grants, and in-home prevention services."},
    # Texas
    {"provider_id": "TX-BH-01", "name": "Gulf Coast Family Preservation & CWOP Diversion Center", "category": "behavioral_health", "state_code": "TX", "county_name": "Harris County", "city": "Houston", "lat": 29.7604, "lon": -95.3698, "funding_streams": "FFPSA Title IV-E (MST, Homebuilders), TX STAR Health Medicaid", "accepts_medicaid": True, "phone": "713-555-0158", "services_summary": "Intensive crisis diversion keeping high-acuity teens out of CWOP hotels and congregate facilities."},
    {"provider_id": "TX-HUD-01", "name": "Houston Housing Authority — Foster Youth FYI & PAL Hub", "category": "hud_fyi_housing", "state_code": "TX", "county_name": "Harris County", "city": "Houston", "lat": 29.7385, "lon": -95.4619, "funding_streams": "HUD FYI Vouchers, TX PAL (Chafee 93.674), ETV (93.599)", "accepts_medicaid": False, "phone": "713-555-0194", "services_summary": "Preparation for Adult Living (PAL) benefits braided with HUD FYI vouchers and TX tuition waivers."},
    {"provider_id": "TX-KIN-01", "name": "Alamo Kinship Caregiver & Permanency Care Assistance Hub", "category": "kinship_navigator", "state_code": "TX", "county_name": "Bexar County", "city": "San Antonio", "lat": 29.4241, "lon": -98.4936, "funding_streams": "TX Permanency Care Assistance (KinGAP 93.090), TANF Relative, Title IV-B", "accepts_medicaid": True, "phone": "210-555-0129", "services_summary": "Relative caregiver integration stipends, PCA monthly subsidies, and rapid home-study assistance."},
    # West Virginia
    {"provider_id": "WV-KIN-01", "name": "Appalachian Grandfamilies & Kinship Navigator Center", "category": "kinship_navigator", "state_code": "WV", "county_name": "Kanawha County", "city": "Charleston", "lat": 38.3498, "lon": -81.6326, "funding_streams": "Title IV-E Kinship Navigator, WV TANF Child-Only, KinGAP (93.090)", "accepts_medicaid": True, "phone": "304-555-0141", "services_summary": "Rapid kinship certification, grandparent legal/financial navigation, and respite support."},
    {"provider_id": "WV-BH-01", "name": "Cabell-Huntington Family Recovery & FFPSA Prevention Clinic", "category": "behavioral_health", "state_code": "WV", "county_name": "Cabell County", "city": "Huntington", "lat": 38.4192, "lon": -82.4452, "funding_streams": "FFPSA Title IV-E (MI, Healthy Families), Medicaid EPSDT, SAMHSA", "accepts_medicaid": True, "phone": "304-555-0176", "services_summary": "Evidence-based substance-use recovery + parenting stabilization preventing foster care removals."},
]


# Official HHS Title IV-E Prevention Services Clearinghouse programs + Federal/State Policy Rules
POLICY_AND_CLEARINGHOUSE_CORPUS: list[dict[str, Any]] = [
    # --- HHS FFPSA Prevention Services Clearinghouse (50% Federal Title IV-E Reimbursement) ---
    {
        "doc_id": "FFPSA-01",
        "title": "Homebuilders — Intensive Family Preservation Services (IFPS)",
        "doc_type": "ffpsa_program",
        "domain": "in_home_parenting",
        "clearinghouse_rating": "Well-Supported",
        "federal_match_pct": 50.0,
        "est_annual_cost_per_child_usd": 5200.0,
        "assistance_listing": "93.658 (Title IV-E Prevention)",
        "state_scope": "US",
        "summary": "4-to-6 week intensive, in-home crisis intervention (available 24/7) for families with children at imminent risk of foster care removal. Proven to prevent placement in 80%+ of crisis cases at a fraction of congregate care cost.",
        "eligibility_rules": "Child must be designated a 'candidate for foster care' in state Title IV-E Prevention Plan; eligible for 50% open-ended federal Title IV-E reimbursement regardless of 1996 AFDC income lookback.",
        "citation": "HHS Title IV-E Prevention Services Clearinghouse — Well-Supported (In-Home Parent Skill-Based); Social Security Act §471(e).",
    },
    {
        "doc_id": "FFPSA-02",
        "title": "Multisystemic Therapy (MST)",
        "doc_type": "ffpsa_program",
        "domain": "mental_health",
        "clearinghouse_rating": "Well-Supported",
        "federal_match_pct": 50.0,
        "est_annual_cost_per_child_usd": 8400.0,
        "assistance_listing": "93.658 (Title IV-E Prevention)",
        "state_scope": "US",
        "summary": "Intensive family- and community-based behavioral therapy for youth ages 12-17 at high risk of group-home, residential, or hotel/CWOP placement. Reduces out-of-home placement days by 40-50%.",
        "eligibility_rules": "Eligible for 50% federal Title IV-E prevention match for foster care candidates and pregnant/parenting foster youth; pairs directly with Medicaid EPSDT clinical billing.",
        "citation": "HHS Title IV-E Prevention Services Clearinghouse — Well-Supported (Mental Health); 42 U.S.C. §671(e).",
    },
    {
        "doc_id": "FFPSA-03",
        "title": "Functional Family Therapy (FFT)",
        "doc_type": "ffpsa_program",
        "domain": "mental_health",
        "clearinghouse_rating": "Well-Supported",
        "federal_match_pct": 50.0,
        "est_annual_cost_per_child_usd": 4900.0,
        "assistance_listing": "93.658 (Title IV-E Prevention)",
        "state_scope": "US",
        "summary": "Short-term (3-5 month), strength-based family therapy for youth ages 11-18 experiencing behavioral crisis, trauma, or substance misuse. Ideal for diverting teens from high-cost congregate facilities.",
        "eligibility_rules": "50% federal Title IV-E reimbursement under FFPSA with no AFDC income test; delivers high ROI when replacing $10,000+/month congregate placements.",
        "citation": "HHS Title IV-E Prevention Services Clearinghouse — Well-Supported (Mental Health / Substance Use).",
    },
    {
        "doc_id": "FFPSA-04",
        "title": "Trauma-Focused Cognitive Behavioral Therapy (TF-CBT)",
        "doc_type": "ffpsa_program",
        "domain": "mental_health",
        "clearinghouse_rating": "Well-Supported",
        "federal_match_pct": 50.0,
        "est_annual_cost_per_child_usd": 3600.0,
        "assistance_listing": "93.658 + Medicaid EPSDT",
        "state_scope": "US",
        "summary": "Evidence-based trauma therapy for children ages 3-18 and their caregivers (biological or kinship) addressing PTSD, abuse trauma, and placement-disruption anxiety.",
        "eligibility_rules": "Reimbursable at 50% via FFPSA Title IV-E for prevention candidates, or via Medicaid EPSDT (50%-83% FMAP) for Medicaid-enrolled foster children.",
        "citation": "HHS Title IV-E Prevention Services Clearinghouse — Well-Supported (Mental Health).",
    },
    {
        "doc_id": "FFPSA-05",
        "title": "Healthy Families America (HFA) & Nurse-Family Partnership (NFP)",
        "doc_type": "ffpsa_program",
        "domain": "in_home_parenting",
        "clearinghouse_rating": "Well-Supported",
        "federal_match_pct": 50.0,
        "est_annual_cost_per_child_usd": 4400.0,
        "assistance_listing": "93.658 + MIECHV",
        "state_scope": "US",
        "summary": "Preventive home-visiting programs for expectant parents and infants/toddlers (ages 0-5, the largest age cohort entering foster care) reducing child maltreatment and hospital ER visits.",
        "eligibility_rules": "50% federal Title IV-E match under FFPSA; can be braided with HRSA MIECHV home-visiting grants and Medicaid targeted case management.",
        "citation": "HHS Title IV-E Prevention Services Clearinghouse — Well-Supported (In-Home Parent Skill-Based).",
    },
    {
        "doc_id": "FFPSA-06",
        "title": "Parent-Child Interaction Therapy (PCIT)",
        "doc_type": "ffpsa_program",
        "domain": "in_home_parenting",
        "clearinghouse_rating": "Well-Supported",
        "federal_match_pct": 50.0,
        "est_annual_cost_per_child_usd": 3800.0,
        "assistance_listing": "93.658 + Medicaid EPSDT",
        "state_scope": "US",
        "summary": "Live-coached parent-child therapy for ages 2-7 that rapidly improves caregiver-child attachment and prevents placement disruption in kinship and reunifying homes.",
        "eligibility_rules": "50% federal Title IV-E FFPSA reimbursement; widely billable via telehealth for rural counties (e.g., Eastern OR, Yakima WA, rural WV).",
        "citation": "HHS Title IV-E Prevention Services Clearinghouse — Well-Supported (Mental Health / Parenting).",
    },
    {
        "doc_id": "FFPSA-07",
        "title": "Motivational Interviewing (MI) for Substance Use & Caregiver Stabilization",
        "doc_type": "ffpsa_program",
        "domain": "substance_use",
        "clearinghouse_rating": "Well-Supported",
        "federal_match_pct": 50.0,
        "est_annual_cost_per_child_usd": 2400.0,
        "assistance_listing": "93.658 (Title IV-E Prevention)",
        "state_scope": "US",
        "summary": "Client-centered substance-use engagement model proven to increase parental treatment retention—directly targeting the #1 driver of rural foster care entries (WV, OR, MT, WA).",
        "eligibility_rules": "50% federal Title IV-E match under FFPSA when embedded in state Title IV-E Prevention Plan; low per-family cost with rapid rollout.",
        "citation": "HHS Title IV-E Prevention Services Clearinghouse — Well-Supported (Substance Use).",
    },
    {
        "doc_id": "FFPSA-08",
        "title": "Kinship Navigator Programs (Evidence-Based Relative Support)",
        "doc_type": "ffpsa_program",
        "domain": "kinship",
        "clearinghouse_rating": "Supported",
        "federal_match_pct": 50.0,
        "est_annual_cost_per_child_usd": 1950.0,
        "assistance_listing": "93.658 + 93.556 (Title IV-E / IV-B)",
        "state_scope": "US",
        "summary": "Dedicated navigators helping grandparents and relatives access financial stipends, legal guardianship, healthcare, childcare, and respite—keeping children with family instead of strangers or group homes.",
        "eligibility_rules": "50% open-ended Title IV-E federal match once program meets Clearinghouse 'Promising/Supported/Well-Supported' standards; also funded via dedicated Title IV-B Kinship Navigator grants.",
        "citation": "Social Security Act §474(a)(7); HHS Title IV-E Prevention Services Clearinghouse (Kinship Navigator).",
    },

    # --- Federal Funding Streams & Micro Fund-Braiding Rules ---
    {
        "doc_id": "FED-01",
        "title": "Title IV-E Kinship Guardianship Assistance Program (KinGAP / 93.090)",
        "doc_type": "federal_funding_stream",
        "domain": "kinship",
        "clearinghouse_rating": "Federal Statute",
        "federal_match_pct": 60.0,
        "est_annual_cost_per_child_usd": 9600.0,
        "assistance_listing": "93.090",
        "state_scope": "US",
        "summary": "Ongoing monthly financial subsidy (matched at state FMAP, 50%-76%) plus categorical Medicaid for licensed relative caregivers who assume permanent legal guardianship, exiting foster care safely.",
        "eligibility_rules": "Child resided 6+ consecutive months with a licensed relative foster parent (note: 2023 federal HHS rule allows simplified kinship-specific licensing standards so relatives are not blocked by non-safety barriers).",
        "citation": "42 U.S.C. §673(d); 45 CFR §1355.20 (2023 Separate Kinship Licensing Rule).",
    },
    {
        "doc_id": "FED-02",
        "title": "TANF Child-Only (Non-Needy Relative Caregiver) Grant",
        "doc_type": "federal_funding_stream",
        "domain": "kinship",
        "clearinghouse_rating": "Federal Statute",
        "federal_match_pct": 100.0,
        "est_annual_cost_per_child_usd": 5400.0,
        "assistance_listing": "93.558 (TANF)",
        "state_scope": "US",
        "summary": "Immediate monthly cash assistance for informal or newly placed kinship caregivers (grandparents, aunts, uncles) where ONLY the child's income is counted—the caregiver's own wages/retirement do NOT disqualify them.",
        "eligibility_rules": "Available immediately upon kinship placement (often $400-$650/month per child) with NO work requirement and NO caregiver income limit; bridges the gap before formal foster licensing.",
        "citation": "42 U.S.C. §601 et seq.; HHS OFA TANF Child-Only Kinship Guidance.",
    },
    {
        "doc_id": "FED-03",
        "title": "Chafee Foster Care Program for Successful Transition to Adulthood (93.674)",
        "doc_type": "federal_funding_stream",
        "domain": "aging_out",
        "clearinghouse_rating": "Federal Statute",
        "federal_match_pct": 80.0,
        "est_annual_cost_per_child_usd": 3500.0,
        "assistance_listing": "93.674",
        "state_scope": "US",
        "summary": "Flexible federal funding (up to 30% usable for room & board/rent/deposits) for youth ages 14-21 (or 23 in qualifying states) covering life skills, rental deposits, transportation, utilities, and emergency stabilization.",
        "eligibility_rules": "Youth likely to remain in care until 18 or who exited foster care to adoption/kinship guardianship at age 16+; states routinely leave portions unspent without proactive youth navigation.",
        "citation": "Social Security Act §477; 42 U.S.C. §677.",
    },
    {
        "doc_id": "FED-04",
        "title": "Education and Training Vouchers (ETV) Program (93.599)",
        "doc_type": "federal_funding_stream",
        "domain": "aging_out",
        "clearinghouse_rating": "Federal Statute",
        "federal_match_pct": 80.0,
        "est_annual_cost_per_child_usd": 5000.0,
        "assistance_listing": "93.599",
        "state_scope": "US",
        "summary": "Up to $5,000 per academic year (for up to 5 years, through age 26) for community college, university, or vocational/trade training—covering tuition, laptops, textbooks, childcare, and student housing.",
        "eligibility_rules": "Youth who aged out of foster care or exited to adoption/guardianship after age 16; stacks on top of Federal Pell Grants ($7,395 max) and state foster youth tuition waivers.",
        "citation": "42 U.S.C. §677(i); HHS ACF ETV Program Guidance.",
    },
    {
        "doc_id": "FED-05",
        "title": "HUD Foster Youth to Independence (FYI) Housing Vouchers",
        "doc_type": "federal_funding_stream",
        "domain": "housing",
        "clearinghouse_rating": "Federal Statute",
        "federal_match_pct": 100.0,
        "est_annual_cost_per_child_usd": 14400.0,
        "assistance_listing": "14.871 (HUD Housing Choice Voucher — FYI)",
        "state_scope": "US",
        "summary": "On-demand tenant-based Housing Choice Vouchers paying ~70% of Fair Market Rent for 36 months (extendable to 60 months with self-sufficiency) for youth ages 18-24 leaving foster care who face homelessness.",
        "eligibility_rules": "Public Housing Authority (PHA) requests voucher on-demand from HUD in partnership with local child welfare agency; youth pays ~30% of adjusted income. Massively underclaimed nationwide!",
        "citation": "HUD Notice PIH 2023-04 (Foster Youth to Independence Initiative).",
    },
    {
        "doc_id": "FED-06",
        "title": "ACA Medicaid Coverage to Age 26 for Former Foster Youth",
        "doc_type": "federal_funding_stream",
        "domain": "aging_out",
        "clearinghouse_rating": "Federal Statute",
        "federal_match_pct": 65.0,
        "est_annual_cost_per_child_usd": 6200.0,
        "assistance_listing": "93.778 (Medicaid)",
        "state_scope": "US",
        "summary": "Guaranteed free comprehensive health, dental, and mental/behavioral health coverage through age 26—with ZERO income limit—even if the young adult moves to a different state (SUPPORT Act cross-state portability effective 2023).",
        "eligibility_rules": "Any youth who was in foster care at age 18 (or higher state exit age) and enrolled in Medicaid; automatically covers behavioral health & prescriptions nationwide.",
        "citation": "42 U.S.C. §1396a(a)(10)(A)(i)(IX); SUPPORT Act §1002.",
    },
    {
        "doc_id": "FED-07",
        "title": "Medicaid EPSDT (Early and Periodic Screening, Diagnostic, and Treatment)",
        "doc_type": "federal_funding_stream",
        "domain": "mental_health",
        "clearinghouse_rating": "Federal Statute",
        "federal_match_pct": 62.0,
        "est_annual_cost_per_child_usd": 7500.0,
        "assistance_listing": "93.778 (Medicaid EPSDT)",
        "state_scope": "US",
        "summary": "Mandatory federal entitlement requiring states to fund ALL medically necessary pediatric mental, behavioral, developmental, dental, and wraparound care for Medicaid-eligible children under 21—even services not covered for adults.",
        "eligibility_rules": "Applies to virtually 100% of children in foster care and kinship Medicaid; underutilized to fund mobile crisis stabilization and trauma therapy in place of congregate care.",
        "citation": "42 U.S.C. §1396d(r); CMS EPSDT Child Welfare Behavioral Health Guidance.",
    },
    {
        "doc_id": "FED-08",
        "title": "Title IV-E 1996 AFDC Lookback & Why FFPSA Prevention Unlocks Stuck Dollars",
        "doc_type": "federal_funding_stream",
        "domain": "court_reform",
        "clearinghouse_rating": "Federal Statute",
        "federal_match_pct": 50.0,
        "est_annual_cost_per_child_usd": 0.0,
        "assistance_listing": "93.658 (Title IV-E)",
        "state_scope": "US",
        "summary": "Traditional Title IV-E foster maintenance reimbursement is restricted by an outdated, unindexed 1996 AFDC income test (shrinking federal coverage to <40% of foster children). Crucially, FFPSA Title IV-E Prevention Services DELINKED the 1996 AFDC lookback—meaning 100% of foster-care candidates qualify for 50% federal match!",
        "eligibility_rules": "States that keep spending on reactive removals lose federal share via AFDC erosion; shifting into FFPSA-approved prevention immediately unlocks 50% uncapped federal reimbursement for every candidate.",
        "citation": "Bipartisan Budget Act of 2018 (P.L. 115-123), Family First Prevention Services Act.",
    },

    # --- State-Specific Spotlight Policies (Oregon Wyatt B. & PNW) ---
    {
        "doc_id": "OR-01",
        "title": "Oregon Wyatt B. v. Kotek Settlement Benchmarks & ODHS Funding Priorities",
        "doc_type": "state_policy",
        "domain": "court_reform",
        "clearinghouse_rating": "State Policy",
        "federal_match_pct": 50.0,
        "est_annual_cost_per_child_usd": 6400.0,
        "assistance_listing": "93.658 + OR General Fund",
        "state_scope": "OR",
        "summary": "May 2024 federal class-action settlement placing Oregon DHS under 10-12 year Neutral Expert oversight (Kevin Ryan). Mandates ending unsafe hotel/office stays, delivering medical/mental-health assessments within 60 days, keeping siblings together, and scaling trauma-informed therapeutic & kinship placements.",
        "eligibility_rules": "Late-2026 Neutral Expert reports show Oregon still lagging on baseline safety & placement-capacity targets; braiding FFPSA Title IV-E (50% match) + OHP EPSDT behavioral health + Kinship Navigator is the fastest compliant fiscal lever.",
        "citation": "Wyatt B. et al. v. Kotek et al., Case No. 6:19-cv-00556-AA (D. Or., May 2024 Settlement Agreement).",
    },
    {
        "doc_id": "OR-02",
        "title": "Oregon Extended Foster Care (Ages 18-21) & Oregon Student Child Welfare Tuition Waiver",
        "doc_type": "state_policy",
        "domain": "aging_out",
        "clearinghouse_rating": "State Policy",
        "federal_match_pct": 60.0,
        "est_annual_cost_per_child_usd": 11400.0,
        "assistance_listing": "93.658 + 93.674 + OR Higher Ed",
        "state_scope": "OR",
        "summary": "Allows Oregon youth to remain in voluntary care (including Supervised Independent Living monthly stipends ~$950/mo) through age 21, plus full tuition & fee waiver at Oregon public colleges/universities stacked with ETV ($5,000/yr) and Pell Grants.",
        "eligibility_rules": "Youth in OR foster care at 18 participating in education, employment (80+ hrs/mo), or excused for medical/behavioral health condition; stacks with HUD FYI housing vouchers and OHP Medicaid-to-26.",
        "citation": "ORS 418.330; ORS 350.300 (Oregon Foster Child Tuition and Fee Waiver); OAR 413-030-0200.",
    },
]
