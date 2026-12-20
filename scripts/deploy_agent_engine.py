"""Deploy CareLedger's ADK v2 swarm to Google Cloud Vertex AI Agent Engine.

Prerequisites (one-time):
    gcloud auth application-default login
    uv pip install "google-cloud-agentplatform[agent-engines]"

Usage:
    GOOGLE_CLOUD_PROJECT=harvestbridge-food-equity uv run python scripts/deploy_agent_engine.py
"""

from __future__ import annotations

import logging
import os
import subprocess
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    project = os.environ.get("GOOGLE_CLOUD_PROJECT") or os.environ.get("BIGQUERY_PROJECT") or "harvestbridge-food-equity"
    region = os.environ.get("GOOGLE_CLOUD_LOCATION", "us-central1")
    display_name = os.environ.get("AGENT_ENGINE_NAME", "careledger-foster-care-swarm")

    logger.info("Building careledger wheel...")
    subprocess.run(["uv", "build", "--wheel"], cwd=str(PROJECT_ROOT), check=True)
    wheels = sorted((PROJECT_ROOT / "dist").glob("careledger-*.whl"))
    if not wheels:
        raise SystemExit("Failed to build careledger wheel in dist/.")
    wheel_path = wheels[-1]

    adk_bin = Path(sys.executable).parent / "adk"
    cmd = [
        str(adk_bin),
        "deploy",
        "agent_engine",
        f"--project={project}",
        f"--region={region}",
        f"--display_name={display_name}",
        "--python_version=3.12",
        f"--extra_packages={wheel_path}",
        "--update_if_exists",
        str(PROJECT_ROOT / "careledger_agent"),
    ]
    logger.info("Deploying CareLedger ADK v2 swarm to Vertex AI Agent Engine (%s / %s)...", project, region)
    subprocess.run(cmd, cwd=str(PROJECT_ROOT), check=True)


if __name__ == "__main__":
    main()
