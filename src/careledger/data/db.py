"""Unified DataBackend for CareLedger: BigQuery GIS/Vector Search + Local SQLite Mirror.

In production on Google Cloud (when BIGQUERY_PROJECT is configured and reachable),
analytical & spatial queries run against BigQuery GIS (`ST_DISTANCE`, `ST_GEOGPOINT`).
For instant local/offline development and testing, CareLedger seamlessly mirrors the
exact same schema into SQLite with Haversine GIS distance math and cosine semantic search.
"""

from __future__ import annotations

import logging
import math
import re
import sqlite3
from collections import Counter
from pathlib import Path
from typing import Any

from careledger.config import Settings, get_settings
from careledger.data.seed_datasets import (
    CARE_PROVIDERS,
    COUNTY_HOTSPOTS,
    POLICY_AND_CLEARINGHOUSE_CORPUS,
    build_state_records,
)

logger = logging.getLogger(__name__)

_TOKEN_RE = re.compile(r"[a-z0-9]{2,}")


def _tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in kilometers (local GIS mirror of BigQuery ST_DISTANCE)."""
    r = 6371.0088
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2.0) ** 2
    return 2.0 * r * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))


class CareLedgerDB:
    """Dual-backend repository (BigQuery GIS or Local SQLite mirror)."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.db_path: Path = self.settings.resolved_local_db_path
        self._bq_client: Any = None
        self.active_backend: str = "local"
        self._init_backend()

    def _init_backend(self) -> None:
        mode = self.settings.data_backend
        project = self.settings.resolved_bq_project
        if mode in ("auto", "bigquery") and project:
            try:
                from google.cloud import bigquery

                client = bigquery.Client(project=project)
                dataset_ref = f"{project}.{self.settings.bigquery_dataset}"
                client.get_dataset(dataset_ref)
                self._bq_client = client
                self.active_backend = "bigquery"
                logger.info("CareLedger connected to BigQuery dataset %s", dataset_ref)
                return
            except Exception as exc:  # noqa: BLE001
                if mode == "bigquery":
                    raise RuntimeError(f"BigQuery backend forced but unavailable: {exc}") from exc
                logger.info("BigQuery unavailable (%s); using local SQLite mirror at %s", exc, self.db_path)

        self.active_backend = "local"
        self.ensure_local_db()

    # ------------------------------------------------------------------
    # Local SQLite bootstrap & connection
    # ------------------------------------------------------------------
    def _connect(self) -> sqlite3.Connection:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def ensure_local_db(self, live_usaspending: dict[str, dict[str, float]] | None = None, force_refresh: bool = False) -> None:
        """Create and seed the local SQLite database if missing or refresh requested."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = self._connect()
        try:
            cur = conn.cursor()
            cur.executescript(
                """
                CREATE TABLE IF NOT EXISTS state_child_welfare_audit (
                    state_code TEXT PRIMARY KEY,
                    state_name TEXT NOT NULL,
                    region TEXT NOT NULL,
                    lat REAL NOT NULL,
                    lon REAL NOT NULL,
                    foster_care_population INTEGER NOT NULL,
                    rate_per_1000_children REAL NOT NULL,
                    title_ive_foster_usd REAL NOT NULL,
                    title_ivb_prevention_usd REAL NOT NULL,
                    chafee_etv_usd REAL NOT NULL,
                    kingap_usd REAL NOT NULL,
                    total_federal_usd REAL NOT NULL,
                    est_state_local_usd REAL NOT NULL,
                    total_system_spend_usd REAL NOT NULL,
                    spend_per_child_usd REAL NOT NULL,
                    congregate_care_pct REAL NOT NULL,
                    kinship_placement_pct REAL NOT NULL,
                    placement_moves_per_1000_days REAL NOT NULL,
                    aging_out_annual INTEGER NOT NULL,
                    ffpsa_prevention_claim_pct REAL NOT NULL,
                    unclaimed_ffpsa_est_usd REAL NOT NULL,
                    dollar_to_stability_gap_score REAL NOT NULL,
                    court_oversight_case TEXT,
                    data_quality_note TEXT,
                    data_source TEXT NOT NULL,
                    fiscal_year INTEGER NOT NULL
                );

                CREATE TABLE IF NOT EXISTS county_gis_hotspots (
                    county_fips TEXT PRIMARY KEY,
                    county_name TEXT NOT NULL,
                    state_code TEXT NOT NULL,
                    region TEXT NOT NULL,
                    lat REAL NOT NULL,
                    lon REAL NOT NULL,
                    foster_care_children INTEGER NOT NULL,
                    cdc_svi_score REAL NOT NULL,
                    samhsa_clinics_per_100k REAL NOT NULL,
                    foster_bed_deficit INTEGER NOT NULL,
                    congregate_care_pct REAL NOT NULL,
                    kinship_pct REAL NOT NULL,
                    school_disruption_pct REAL NOT NULL,
                    hotel_office_stays_risk TEXT NOT NULL,
                    rural_flag INTEGER NOT NULL,
                    priority_score REAL NOT NULL,
                    key_gap_summary TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS care_providers_gis (
                    provider_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    category TEXT NOT NULL,
                    state_code TEXT NOT NULL,
                    county_name TEXT NOT NULL,
                    city TEXT NOT NULL,
                    lat REAL NOT NULL,
                    lon REAL NOT NULL,
                    funding_streams TEXT NOT NULL,
                    accepts_medicaid INTEGER NOT NULL,
                    phone TEXT NOT NULL,
                    services_summary TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS ffpsa_clearinghouse_and_policies (
                    doc_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    doc_type TEXT NOT NULL,
                    domain TEXT NOT NULL,
                    clearinghouse_rating TEXT NOT NULL,
                    federal_match_pct REAL NOT NULL,
                    est_annual_cost_per_child_usd REAL NOT NULL,
                    assistance_listing TEXT,
                    state_scope TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    eligibility_rules TEXT NOT NULL,
                    citation TEXT NOT NULL
                );
                """
            )
            existing = cur.execute("SELECT COUNT(*) FROM state_child_welfare_audit").fetchone()[0]
            if existing == 0 or force_refresh:
                cur.execute("DELETE FROM state_child_welfare_audit")
                cur.execute("DELETE FROM county_gis_hotspots")
                cur.execute("DELETE FROM care_providers_gis")
                cur.execute("DELETE FROM ffpsa_clearinghouse_and_policies")

                states = build_state_records(live_usaspending)
                cur.executemany(
                    """
                    INSERT INTO state_child_welfare_audit VALUES (
                        :state_code, :state_name, :region, :lat, :lon,
                        :foster_care_population, :rate_per_1000_children,
                        :title_ive_foster_usd, :title_ivb_prevention_usd,
                        :chafee_etv_usd, :kingap_usd, :total_federal_usd,
                        :est_state_local_usd, :total_system_spend_usd,
                        :spend_per_child_usd, :congregate_care_pct,
                        :kinship_placement_pct, :placement_moves_per_1000_days,
                        :aging_out_annual, :ffpsa_prevention_claim_pct,
                        :unclaimed_ffpsa_est_usd, :dollar_to_stability_gap_score,
                        :court_oversight_case, :data_quality_note,
                        :data_source, :fiscal_year
                    )
                    """,
                    states,
                )

                cur.executemany(
                    """
                    INSERT INTO county_gis_hotspots VALUES (
                        :county_fips, :county_name, :state_code, :region, :lat, :lon,
                        :foster_care_children, :cdc_svi_score, :samhsa_clinics_per_100k,
                        :foster_bed_deficit, :congregate_care_pct, :kinship_pct,
                        :school_disruption_pct, :hotel_office_stays_risk,
                        :rural_flag, :priority_score, :key_gap_summary
                    )
                    """,
                    [{**c, "rural_flag": int(bool(c["rural_flag"]))} for c in COUNTY_HOTSPOTS],
                )

                cur.executemany(
                    """
                    INSERT INTO care_providers_gis VALUES (
                        :provider_id, :name, :category, :state_code, :county_name, :city,
                        :lat, :lon, :funding_streams, :accepts_medicaid, :phone, :services_summary
                    )
                    """,
                    [{**p, "accepts_medicaid": int(bool(p["accepts_medicaid"]))} for p in CARE_PROVIDERS],
                )

                cur.executemany(
                    """
                    INSERT INTO ffpsa_clearinghouse_and_policies VALUES (
                        :doc_id, :title, :doc_type, :domain, :clearinghouse_rating,
                        :federal_match_pct, :est_annual_cost_per_child_usd,
                        :assistance_listing, :state_scope, :summary, :eligibility_rules, :citation
                    )
                    """,
                    POLICY_AND_CLEARINGHOUSE_CORPUS,
                )
                conn.commit()
        finally:
            conn.close()

    # ------------------------------------------------------------------
    # Query Methods (BigQuery + SQLite Parity)
    # ------------------------------------------------------------------
    def _bq_table(self, name: str) -> str:
        return f"`{self.settings.resolved_bq_project}.{self.settings.bigquery_dataset}.{name}`"

    def get_states(
        self,
        state_code: str | None = None,
        region: str | None = None,
        sort_by: str = "dollar_to_stability_gap_score",
        limit: int = 51,
    ) -> list[dict[str, Any]]:
        allowed_sort = {
            "dollar_to_stability_gap_score",
            "foster_care_population",
            "total_system_spend_usd",
            "spend_per_child_usd",
            "unclaimed_ffpsa_est_usd",
            "rate_per_1000_children",
            "congregate_care_pct",
            "aging_out_annual",
        }
        order_col = sort_by if sort_by in allowed_sort else "dollar_to_stability_gap_score"

        if self.active_backend == "bigquery" and self._bq_client is not None:
            from google.cloud import bigquery

            clauses = []
            params = []
            if state_code:
                clauses.append("UPPER(state_code) = UPPER(@state_code)")
                params.append(bigquery.ScalarQueryParameter("state_code", "STRING", state_code))
            if region:
                clauses.append("UPPER(region) = UPPER(@region)")
                params.append(bigquery.ScalarQueryParameter("region", "STRING", region))
            where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
            sql = (
                f"SELECT * EXCEPT(centroid) FROM {self._bq_table('state_child_welfare_audit')} "
                f"{where} ORDER BY {order_col} DESC LIMIT @lim"
            )
            params.append(bigquery.ScalarQueryParameter("lim", "INT64", int(limit)))
            job_cfg = bigquery.QueryJobConfig(query_parameters=params)
            return [dict(r) for r in self._bq_client.query(sql, job_config=job_cfg).result()]

        conn = self._connect()
        try:
            clauses = []
            args: list[Any] = []
            if state_code:
                clauses.append("UPPER(state_code) = UPPER(?)")
                args.append(state_code.strip())
            if region:
                clauses.append("UPPER(region) = UPPER(?)")
                args.append(region.strip())
            where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
            sql = f"SELECT * FROM state_child_welfare_audit {where} ORDER BY {order_col} DESC LIMIT ?"
            args.append(int(limit))
            rows = conn.execute(sql, args).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def get_national_summary(self) -> dict[str, Any]:
        states = self.get_states(limit=60)
        if not states:
            return {}
        total_kids = sum(s["foster_care_population"] for s in states)
        total_fed = sum(s["total_federal_usd"] for s in states)
        total_spend = sum(s["total_system_spend_usd"] for s in states)
        total_unclaimed = sum(s["unclaimed_ffpsa_est_usd"] for s in states)
        total_aging_out = sum(s["aging_out_annual"] for s in states)
        avg_gap = round(sum(s["dollar_to_stability_gap_score"] for s in states) / len(states), 1)
        avg_cong = round(sum(s["congregate_care_pct"] for s in states) / len(states), 1)
        avg_kin = round(sum(s["kinship_placement_pct"] for s in states) / len(states), 1)
        court_count = sum(1 for s in states if s.get("court_oversight_case"))
        return {
            "jurisdictions_covered": len(states),
            "total_foster_care_population": total_kids,
            "total_federal_obligations_usd": round(total_fed, 0),
            "total_system_spend_usd": round(total_spend, 0),
            "est_unclaimed_ffpsa_usd": round(total_unclaimed, 0),
            "total_aging_out_annual": total_aging_out,
            "avg_dollar_to_stability_gap": avg_gap,
            "avg_congregate_care_pct": avg_cong,
            "avg_kinship_placement_pct": avg_kin,
            "states_under_court_oversight": court_count,
            "active_backend": self.active_backend,
        }

    def get_county_hotspots(
        self,
        state_code: str | None = None,
        region: str | None = None,
        min_svi: float = 0.0,
        near_lat: float | None = None,
        near_lon: float | None = None,
        radius_km: float | None = None,
        limit: int = 30,
    ) -> list[dict[str, Any]]:
        if self.active_backend == "bigquery" and self._bq_client is not None:
            from google.cloud import bigquery

            clauses = ["cdc_svi_score >= @min_svi"]
            params: list[Any] = [bigquery.ScalarQueryParameter("min_svi", "FLOAT64", float(min_svi))]
            if state_code:
                clauses.append("UPPER(state_code) = UPPER(@state_code)")
                params.append(bigquery.ScalarQueryParameter("state_code", "STRING", state_code))
            if region:
                clauses.append("UPPER(region) = UPPER(@region)")
                params.append(bigquery.ScalarQueryParameter("region", "STRING", region))

            dist_expr = "NULL AS distance_km"
            if near_lat is not None and near_lon is not None:
                dist_expr = "ROUND(ST_DISTANCE(location, ST_GEOGPOINT(@near_lon, @near_lat)) / 1000.0, 1) AS distance_km"
                params.append(bigquery.ScalarQueryParameter("near_lat", "FLOAT64", float(near_lat)))
                params.append(bigquery.ScalarQueryParameter("near_lon", "FLOAT64", float(near_lon)))
                if radius_km is not None:
                    clauses.append("ST_DWITHIN(location, ST_GEOGPOINT(@near_lon, @near_lat), @radius_m)")
                    params.append(bigquery.ScalarQueryParameter("radius_m", "FLOAT64", float(radius_km) * 1000.0))

            sql = (
                f"SELECT * EXCEPT(location), {dist_expr} FROM {self._bq_table('county_gis_hotspots')} "
                f"WHERE {' AND '.join(clauses)} ORDER BY priority_score DESC LIMIT @lim"
            )
            params.append(bigquery.ScalarQueryParameter("lim", "INT64", int(limit)))
            job_cfg = bigquery.QueryJobConfig(query_parameters=params)
            return [dict(r) for r in self._bq_client.query(sql, job_config=job_cfg).result()]

        conn = self._connect()
        try:
            clauses = ["cdc_svi_score >= ?"]
            args: list[Any] = [float(min_svi)]
            if state_code:
                clauses.append("UPPER(state_code) = UPPER(?)")
                args.append(state_code.strip())
            if region:
                clauses.append("UPPER(region) = UPPER(?)")
                args.append(region.strip())
            sql = f"SELECT * FROM county_gis_hotspots WHERE {' AND '.join(clauses)} ORDER BY priority_score DESC"
            rows = [dict(r) for r in conn.execute(sql, args).fetchall()]
            out: list[dict[str, Any]] = []
            for r in rows:
                r["rural_flag"] = bool(r["rural_flag"])
                if near_lat is not None and near_lon is not None:
                    dist = round(haversine_km(near_lat, near_lon, r["lat"], r["lon"]), 1)
                    if radius_km is not None and dist > radius_km:
                        continue
                    r["distance_km"] = dist
                else:
                    r["distance_km"] = None
                out.append(r)
            return out[: int(limit)]
        finally:
            conn.close()

    def find_nearby_providers(
        self,
        lat: float,
        lon: float,
        radius_km: float = 120.0,
        state_code: str | None = None,
        category: str | None = None,
        limit: int = 8,
    ) -> list[dict[str, Any]]:
        if self.active_backend == "bigquery" and self._bq_client is not None:
            from google.cloud import bigquery

            clauses = ["ST_DWITHIN(location, ST_GEOGPOINT(@lon, @lat), @radius_m)"]
            params: list[Any] = [
                bigquery.ScalarQueryParameter("lat", "FLOAT64", float(lat)),
                bigquery.ScalarQueryParameter("lon", "FLOAT64", float(lon)),
                bigquery.ScalarQueryParameter("radius_m", "FLOAT64", float(radius_km) * 1000.0),
            ]
            if state_code:
                clauses.append("UPPER(state_code) = UPPER(@state_code)")
                params.append(bigquery.ScalarQueryParameter("state_code", "STRING", state_code))
            if category:
                clauses.append("LOWER(category) = LOWER(@category)")
                params.append(bigquery.ScalarQueryParameter("category", "STRING", category))
            sql = (
                f"SELECT * EXCEPT(location), "
                f"ROUND(ST_DISTANCE(location, ST_GEOGPOINT(@lon, @lat)) / 1000.0, 1) AS distance_km "
                f"FROM {self._bq_table('care_providers_gis')} "
                f"WHERE {' AND '.join(clauses)} ORDER BY distance_km ASC LIMIT @lim"
            )
            params.append(bigquery.ScalarQueryParameter("lim", "INT64", int(limit)))
            job_cfg = bigquery.QueryJobConfig(query_parameters=params)
            return [dict(r) for r in self._bq_client.query(sql, job_config=job_cfg).result()]

        conn = self._connect()
        try:
            clauses = []
            args: list[Any] = []
            if state_code:
                clauses.append("UPPER(state_code) = UPPER(?)")
                args.append(state_code.strip())
            if category:
                clauses.append("LOWER(category) = LOWER(?)")
                args.append(category.strip())
            where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
            rows = [dict(r) for r in conn.execute(f"SELECT * FROM care_providers_gis {where}", args).fetchall()]
            results = []
            for r in rows:
                r["accepts_medicaid"] = bool(r["accepts_medicaid"])
                dist = round(haversine_km(lat, lon, r["lat"], r["lon"]), 1)
                if dist <= radius_km:
                    r["distance_km"] = dist
                    results.append(r)
            results.sort(key=lambda x: x["distance_km"])
            return results[: int(limit)]
        finally:
            conn.close()

    def search_policies_and_clearinghouse(
        self,
        query: str,
        domain: str | None = None,
        doc_type: str | None = None,
        state_code: str | None = None,
        top_k: int = 6,
    ) -> list[dict[str, Any]]:
        """Semantic search over HHS FFPSA Clearinghouse & federal/state funding statutes.

        When BigQuery backend is active and VECTOR_SEARCH embeddings are populated,
        executes native BigQuery VECTOR_SEARCH; otherwise uses the local TF-IDF cosine mirror.
        """
        if self.active_backend == "bigquery" and self._bq_client is not None:
            try:
                from google.cloud import bigquery

                table_ref = self._bq_table("ffpsa_clearinghouse_and_policies")
                model_ref = self._bq_table("text_embedding_model")
                sql = f"""
                SELECT
                  base.doc_id, base.title, base.doc_type, base.domain,
                  base.clearinghouse_rating, base.federal_match_pct,
                  base.est_annual_cost_per_child_usd, base.assistance_listing,
                  base.state_scope, base.summary, base.eligibility_rules, base.citation,
                  ROUND(1.0 - distance, 4) AS relevance_score
                FROM VECTOR_SEARCH(
                  TABLE {table_ref},
                  'embedding',
                  (SELECT ml_generate_embedding_result AS embedding
                   FROM ML.GENERATE_EMBEDDING(MODEL {model_ref}, (SELECT @q AS content))),
                  top_k => @top_k,
                  distance_type => 'COSINE'
                )
                """
                job_cfg = bigquery.QueryJobConfig(
                    query_parameters=[
                        bigquery.ScalarQueryParameter("q", "STRING", query),
                        bigquery.ScalarQueryParameter("top_k", "INT64", int(top_k)),
                    ]
                )
                bq_rows = [dict(r) for r in self._bq_client.query(sql, job_config=job_cfg).result()]
                if bq_rows:
                    return bq_rows
            except Exception as exc:  # noqa: BLE001
                logger.info("BigQuery VECTOR_SEARCH fallback to local cosine search: %s", exc)

        conn = self._connect()
        try:
            rows = [dict(r) for r in conn.execute("SELECT * FROM ffpsa_clearinghouse_and_policies").fetchall()]
        finally:
            conn.close()

        filtered = []
        for r in rows:
            if domain and r["domain"].lower() != domain.lower():
                continue
            if doc_type and r["doc_type"].lower() != doc_type.lower():
                continue
            if state_code and r["state_scope"] not in ("US", state_code.upper()):
                continue
            filtered.append(r)

        if not filtered:
            return []

        q_tokens = _tokenize(query)
        if not q_tokens:
            return filtered[:top_k]

        # Build corpus IDF for lightweight cosine scoring
        doc_tokens: list[list[str]] = []
        df: Counter[str] = Counter()
        for r in filtered:
            text = " ".join(
                [
                    r["title"],
                    r["title"],  # boost title
                    r["domain"],
                    r["clearinghouse_rating"],
                    r["assistance_listing"] or "",
                    r["summary"],
                    r["eligibility_rules"],
                    r["citation"],
                ]
            )
            toks = _tokenize(text)
            doc_tokens.append(toks)
            df.update(set(toks))

        n_docs = len(filtered)
        q_counts = Counter(q_tokens)
        q_vec = {t: c * (math.log((n_docs + 1) / (df.get(t, 0) + 1)) + 1.0) for t, c in q_counts.items()}
        q_norm = math.sqrt(sum(v * v for v in q_vec.values())) or 1.0

        scored: list[tuple[float, dict[str, Any]]] = []
        for r, toks in zip(filtered, doc_tokens):
            d_counts = Counter(toks)
            d_vec = {t: c * (math.log((n_docs + 1) / (df.get(t, 0) + 1)) + 1.0) for t, c in d_counts.items()}
            d_norm = math.sqrt(sum(v * v for v in d_vec.values())) or 1.0
            dot = sum(q_vec[t] * d_vec.get(t, 0.0) for t in q_vec)
            score = dot / (q_norm * d_norm)
            if state_code and r["state_scope"] == state_code.upper():
                score += 0.12
            scored.append((round(score, 4), {**r, "relevance_score": round(score, 4)}))

        scored.sort(key=lambda item: item[0], reverse=True)
        return [doc for _, doc in scored[: int(top_k)]]


_DB_SINGLETON: CareLedgerDB | None = None


def get_db() -> CareLedgerDB:
    global _DB_SINGLETON
    if _DB_SINGLETON is None:
        _DB_SINGLETON = CareLedgerDB()
    return _DB_SINGLETON
