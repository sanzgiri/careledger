"""Bootstrap CareLedger's local SQLite GIS/semantic mirror (optionally pulling live USAspending.gov data)."""

from __future__ import annotations

import argparse
import logging

from careledger.data.db import CareLedgerDB
from careledger.data.usaspending import fetch_all_child_welfare_streams

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(description="Bootstrap CareLedger datasets.")
    parser.add_argument(
        "--live",
        action="store_true",
        help="Attempt to fetch live federal child-welfare obligations from USAspending.gov API v2.",
    )
    parser.add_argument("--fiscal-year", type=int, default=2025, help="Federal fiscal year for USAspending.gov query.")
    args = parser.parse_args()

    live_data = None
    if args.live:
        logger.info("Querying USAspending.gov API v2 for FY%d child welfare Assistance Listings...", args.fiscal_year)
        live_data = fetch_all_child_welfare_streams(fiscal_year=args.fiscal_year)

    db = CareLedgerDB()
    db.ensure_local_db(live_usaspending=live_data, force_refresh=True)
    summary = db.get_national_summary()
    logger.info(
        "CareLedger database ready at %s | Jurisdictions: %d | Foster Pop: %s | System Spend: $%.2fB | Unclaimed FFPSA Est: $%.1fM",
        db.db_path,
        summary["jurisdictions_covered"],
        f"{summary['total_foster_care_population']:,}",
        summary["total_system_spend_usd"] / 1e9,
        summary["est_unclaimed_ffpsa_usd"] / 1e6,
    )


if __name__ == "__main__":
    main()
