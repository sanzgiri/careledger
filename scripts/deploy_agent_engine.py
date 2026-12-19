"""Deploy CareLedger's ADK v2 root_agent to Google Cloud Vertex AI Agent Engine."""

from __future__ import annotations

import logging
import os

from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)


def main() -> None:
    project = os.environ.get("GOOGLE_CLOUD_PROJECT")
    location = os.environ.get("GOOGLE_CLOUD_LOCATION", "us-central1")
    staging_bucket = os.environ.get("VERTEX_STAGING_BUCKET")
    if not project or not staging_bucket:
        raise SystemExit(
            "Set GOOGLE_CLOUD_PROJECT and VERTEX_STAGING_BUCKET (gs://...) in .env to deploy to Vertex AI Agent Engine."
        )

    import vertexai
    from vertexai import agent_engines

    from careledger_agent.agent import root_agent

    vertexai.init(project=project, location=location, staging_bucket=staging_bucket)
    logger.info("Deploying CareLedger ADK v2 swarm to Vertex AI Agent Engine (%s / %s)...", project, location)

    remote_app = agent_engines.create(
        agent_engine=root_agent,
        display_name="careledger-foster-care-swarm",
        description="CareLedger ADK v2 multi-agent swarm for Child Welfare Funding Audits & Fund Braiding.",
        requirements=[
            "google-adk>=2.0.0",
            "google-genai>=1.0.0",
            "google-cloud-bigquery>=3.25.0",
            "pydantic-settings>=2.6.0",
            "httpx>=0.27.0",
            "python-dotenv>=1.0.1",
        ],
    )
    logger.info("Deployed Vertex AI Agent Engine resource: %s", remote_app.resource_name)


if __name__ == "__main__":
    main()
