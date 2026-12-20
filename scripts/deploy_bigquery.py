"""Deploy CareLedger tables, GIS GEOGRAPHY columns, views, and optional Vector Search index to BigQuery."""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from google.cloud import bigquery

from careledger.config import get_settings
from careledger.data.seed_datasets import (
    CARE_PROVIDERS,
    COUNTY_HOTSPOTS,
    POLICY_AND_CLEARINGHOUSE_CORPUS,
    build_state_records,
)
from careledger.data.usaspending import fetch_all_child_welfare_streams

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(description="Deploy CareLedger BigQuery GIS + Vector Search tables.")
    parser.add_argument(
        "--with-embeddings",
        action="store_true",
        help="Generate Vertex AI embeddings via BigQuery ML.GENERATE_EMBEDDING & build VECTOR INDEX.",
    )
    parser.add_argument(
        "--bq-connection",
        default="us.vertex_ai_conn",
        help="BigQuery Cloud Resource connection ID for Vertex AI remote model (default: us.vertex_ai_conn).",
    )
    args = parser.parse_args()

    settings = get_settings()
    project = settings.resolved_bq_project
    if not project:
        raise SystemExit("Set BIGQUERY_PROJECT or GOOGLE_CLOUD_PROJECT in .env before deploying to BigQuery.")

    dataset_id = f"{project}.{settings.bigquery_dataset}"
    client = bigquery.Client(project=project)

    dataset = bigquery.Dataset(dataset_id)
    dataset.location = "US"
    client.create_dataset(dataset, exists_ok=True)
    logger.info("Ensured BigQuery dataset %s", dataset_id)

    ddl_path = Path(__file__).resolve().parents[1] / "src/careledger/data/bq_schema.sql"
    ddl = (
        ddl_path.read_text(encoding="utf-8")
        .replace("${PROJECT_ID}", project)
        .replace("${DATASET}", settings.bigquery_dataset)
    )
    for stmt in [s.strip() for s in ddl.split(";") if s.strip() and not s.strip().startswith("--")]:
        client.query(stmt).result()
    logger.info("Executed BigQuery GIS DDL and views.")

    live = fetch_all_child_welfare_streams(fiscal_year=2025)
    states = build_state_records(live)
    for row in states:
        row["centroid"] = f"POINT({row['lon']} {row['lat']})"

    counties = [{**c, "location": f"POINT({c['lon']} {c['lat']})"} for c in COUNTY_HOTSPOTS]
    providers = [{**p, "location": f"POINT({p['lon']} {p['lat']})"} for p in CARE_PROVIDERS]
    policies = [{**d, "embedding": []} for d in POLICY_AND_CLEARINGHOUSE_CORPUS]

    uploads = [
        ("state_child_welfare_audit", states),
        ("county_gis_hotspots", counties),
        ("care_providers_gis", providers),
        ("ffpsa_clearinghouse_and_policies", policies),
    ]
    for table_name, rows in uploads:
        table_ref = f"{dataset_id}.{table_name}"
        job_cfg = bigquery.LoadJobConfig(write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE)
        client.load_table_from_json(rows, table_ref, job_config=job_cfg).result()
        logger.info("Loaded %d rows into %s", len(rows), table_ref)

    if args.with_embeddings:
        logger.info("Creating BigQuery ML remote embedding model & generating VECTOR_SEARCH embeddings...")
        embed_sql = [
            f"""
            CREATE MODEL IF NOT EXISTS `{dataset_id}.text_embedding_model`
            REMOTE WITH CONNECTION `{project}.{args.bq_connection}`
            OPTIONS (ENDPOINT = 'gemini-embedding-001')
            """,
            f"""
            CREATE OR REPLACE TABLE `{dataset_id}.ffpsa_clearinghouse_and_policies` AS
            SELECT
              t.* EXCEPT(embedding),
              e.ml_generate_embedding_result AS embedding
            FROM `{dataset_id}.ffpsa_clearinghouse_and_policies` t
            JOIN ML.GENERATE_EMBEDDING(
              MODEL `{dataset_id}.text_embedding_model`,
              (SELECT doc_id, CONCAT(title, ' | ', domain, ' | ', summary, ' | ', eligibility_rules, ' | ', citation) AS content
               FROM `{dataset_id}.ffpsa_clearinghouse_and_policies`),
              STRUCT(TRUE AS flatten_json_output)
            ) e
            ON t.doc_id = e.doc_id
            """,
        ]
        for sql in embed_sql:
            client.query(sql).result()
        logger.info("BigQuery ML embeddings populated on %s.ffpsa_clearinghouse_and_policies!", dataset_id)

    logger.info("BigQuery GIS deployment complete for %s.", dataset_id)


if __name__ == "__main__":
    main()
