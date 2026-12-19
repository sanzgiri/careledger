"""ADK CLI (`adk web .` / `adk run careledger_agent`) & Vertex AI Agent Engine entrypoint."""

from __future__ import annotations

from dotenv import load_dotenv

load_dotenv()

from careledger.agents.swarm import build_careledger_swarm

root_agent = build_careledger_swarm()
