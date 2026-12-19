"""Live USAspending.gov API v2 fetcher for federal child welfare funding streams.

Queries official Assistance Listing (CFDA) obligations by state:
- 93.658: Foster Care — Title IV-E
- 93.659: Adoption Assistance — Title IV-E
- 93.645: Stephanie Tubbs Jones Child Welfare Services (Title IV-B, Subpart 1)
- 93.556: MaryLee Allen Promoting Safe and Stable Families (Title IV-B, Subpart 2)
- 93.674: John H. Chafee Foster Care Program for Successful Transition to Adulthood
- 93.599: Chafee Education and Training Vouchers Program (ETV)
- 93.090: Guardianship Assistance (KinGAP — Title IV-E)
"""

from __future__ import annotations

import logging
from typing import Any

import httpx

logger = logging.getLogger(__name__)

USASPENDING_GEO_URL = "https://api.usaspending.gov/api/v2/search/spending_by_geography/"

CHILD_WELFARE_CFDA: dict[str, list[str]] = {
    "title_ive_foster_usd": ["93.658"],
    "title_ivb_prevention_usd": ["93.645", "93.556"],
    "chafee_etv_usd": ["93.674", "93.599"],
    "kingap_usd": ["93.090"],
}


def fetch_state_obligations_by_cfda(
    cfda_codes: list[str],
    fiscal_year: int = 2025,
    timeout_seconds: float = 12.0,
) -> dict[str, float]:
    """Return {state_code: aggregated_amount_usd} from USAspending.gov for given CFDA codes."""
    payload: dict[str, Any] = {
        "scope": "place_of_performance",
        "geo_layer": "state",
        "filters": {
            "time_period": [
                {
                    "start_date": f"{fiscal_year - 1}-10-01",
                    "end_date": f"{fiscal_year}-09-30",
                }
            ],
            "program_numbers": cfda_codes,
            "award_type_codes": ["02", "03", "04", "05"],
        },
    }
    with httpx.Client(timeout=timeout_seconds) as client:
        resp = client.post(USASPENDING_GEO_URL, json=payload)
        resp.raise_for_status()
        data = resp.json()

    out: dict[str, float] = {}
    for row in data.get("results", []):
        code = (row.get("shape_code") or "").strip().upper()
        amount = float(row.get("aggregated_amount") or 0.0)
        if len(code) == 2 and amount >= 0:
            out[code] = amount
    return out


def fetch_all_child_welfare_streams(fiscal_year: int = 2025) -> dict[str, dict[str, float]]:
    """Fetch all four child-welfare federal buckets from USAspending.gov.

    Returns {state_code: {bucket_name: usd}} or empty dict if offline/unreachable.
    """
    merged: dict[str, dict[str, float]] = {}
    try:
        for bucket, codes in CHILD_WELFARE_CFDA.items():
            per_state = fetch_state_obligations_by_cfda(codes, fiscal_year=fiscal_year)
            for st, amt in per_state.items():
                merged.setdefault(st, {})[bucket] = amt
        logger.info(
            "Fetched live USAspending.gov obligations for %d states (FY%d).",
            len(merged),
            fiscal_year,
        )
        return merged
    except Exception as exc:  # noqa: BLE001
        logger.warning("USAspending.gov live fetch unavailable (%s); using verified baseline.", exc)
        return {}
