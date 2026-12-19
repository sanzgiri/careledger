"""CareLedger Google ADK v2 multi-agent swarm (LlmAgent + optional native BigQueryToolset).

Architecture:
    careledger_orchestrator (root_agent)
      ├── funding_auditor_agent      (Macro 50-state & county GIS Funding-vs-Outcome Auditor)
      ├── policy_architect_agent     (HHS FFPSA Clearinghouse & Federal/State Policy RAG)
      ├── reallocation_brief_agent   (Mode 1 ROI Simulator & FFPSA Claiming Memo Generator)
      └── fund_braiding_agent        (Mode 2 Kinship Caregiver & Aging-Out 18+ Fund Navigator)
"""

from __future__ import annotations

import logging
from typing import Any

from google.adk.agents import LlmAgent

from careledger.config import get_settings
from careledger.tools.agent_tools import (
    braid_funding_package,
    compare_states,
    query_county_gis_hotspots,
    query_state_funding_audit,
    search_ffpsa_clearinghouse,
    simulate_budget_reallocation,
)

logger = logging.getLogger(__name__)


def _maybe_build_bq_toolset() -> list[Any]:
    """Attach ADK v2 native BigQueryToolset (read-only) when BigQuery backend is active."""
    settings = get_settings()
    if settings.data_backend == "local" or not settings.resolved_bq_project:
        return []
    try:
        import google.auth
        from google.adk.integrations.bigquery import BigQueryCredentialsConfig, BigQueryToolset

        credentials, _ = google.auth.default()
        creds_cfg = BigQueryCredentialsConfig(credentials=credentials)
        return [BigQueryToolset(credentials_config=creds_cfg)]
    except Exception as exc:  # noqa: BLE001
        logger.debug("Native BigQueryToolset skipped (%s); using unified CareLedgerDB tools.", exc)
        return []


def build_careledger_swarm(model: str | None = None) -> LlmAgent:
    """Construct the CareLedger ADK v2 multi-agent hierarchy."""
    settings = get_settings()
    model_name = model or settings.gemini_model
    extra_bq_tools = _maybe_build_bq_toolset()

    funding_auditor_agent = LlmAgent(
        name="funding_auditor_agent",
        model=model_name,
        description=(
            "Audits US child welfare funding vs. child stability outcomes across all 50 states + DC "
            "and county-level GIS hotspots (CDC SVI, SAMHSA clinics, foster-bed deficits, Wyatt B. / M.D. v. Abbott oversight)."
        ),
        instruction=(
            "You are the CareLedger Macro Funding-vs-Outcome Auditor. Always ground your answers by calling "
            "query_state_funding_audit, compare_states, or query_county_gis_hotspots. Highlight the Dollar-to-Stability Gap, "
            "unclaimed Title IV-E FFPSA federal matching funds, court oversight cases (e.g., Oregon Wyatt B. v. Kotek, "
            "Texas M.D. v. Abbott), and data accountability alerts (e.g., Washington AFCARS reporting gaps). "
            "Never fabricate numbers; cite exact tool outputs concisely with clear markdown tables or bullets."
        ),
        tools=[
            query_state_funding_audit,
            compare_states,
            query_county_gis_hotspots,
            *extra_bq_tools,
        ],
    )

    policy_architect_agent = LlmAgent(
        name="policy_architect_agent",
        model=model_name,
        description=(
            "Searches the HHS Title IV-E FFPSA Prevention Services Clearinghouse and federal/state statutes "
            "(Title IV-E, 1996 AFDC lookback delinking, KinGAP 93.090, TANF Child-Only, Chafee, ETV, HUD FYI, Medicaid EPSDT & to-26, Wyatt B.)."
        ),
        instruction=(
            "You are the CareLedger Policy & Federal-Match Architect. Always call search_ffpsa_clearinghouse "
            "before citing eligibility rules, clearinghouse ratings (Well-Supported / Supported), federal match percentages, "
            "or statutory citations. Clearly explain how FFPSA Title IV-E prevention delinks the outdated 1996 AFDC lookback "
            "to unlock 50% uncapped federal reimbursement."
        ),
        tools=[search_ffpsa_clearinghouse],
    )

    reallocation_brief_agent = LlmAgent(
        name="reallocation_brief_agent",
        model=model_name,
        description=(
            "Mode 1 ROI Simulator & Executive Memo Generator: models shifting reactive congregate/hotel foster care spending "
            "into upstream FFPSA prevention and kinship support, then drafts cited claiming & reallocation briefs."
        ),
        instruction=(
            "You are the CareLedger Reallocation & Claiming Brief Specialist (Mode 1). Always call simulate_budget_reallocation "
            "and search_ffpsa_clearinghouse to produce a concrete, CFO- and director-ready reallocation brief showing: "
            "(1) children diverted from congregate/hotel care, (2) new 50% federal Title IV-E FFPSA match unlocked, "
            "(3) net reinvestable savings, and (4) Clearinghouse-rated programs with statutory citations."
        ),
        tools=[
            simulate_budget_reallocation,
            search_ffpsa_clearinghouse,
            query_state_funding_audit,
        ],
    )

    fund_braiding_agent = LlmAgent(
        name="fund_braiding_agent",
        model=model_name,
        description=(
            "Mode 2 Micro Fund-Braiding Navigator: builds stacked, already-funded benefit & grant packages "
            "with local GIS-matched providers and 30/60/90-day checklists for Kinship Caregivers or Aging-Out Youth (16-26)."
        ),
        instruction=(
            "You are the CareLedger Fund-Braiding Navigator (Mode 2). For any kinship family or aging-out youth scenario, "
            "always call braid_funding_package (and search_ffpsa_clearinghouse if deeper statutory detail is needed). "
            "Present the total annual dollars unlocked, itemized already-funded programs with Assistance Listing (CFDA) citations, "
            "nearest GIS-matched local support hubs with distance in km, and a clear step-by-step action checklist. "
            "Use compassionate, clear, zero-jargon language for families and caseworkers. Never predict child removal risk."
        ),
        tools=[
            braid_funding_package,
            query_county_gis_hotspots,
            search_ffpsa_clearinghouse,
        ],
    )

    orchestrator = LlmAgent(
        name="careledger_orchestrator",
        model=model_name,
        description=(
            "CareLedger root orchestrator — Follow the Funds, Fix Foster Care. Coordinates Macro Funding Audits, "
            "FFPSA Policy Architecture, Budget Reallocation ROI Briefs, and Micro Fund-Braiding Packages across PNW and all 50 US states."
        ),
        instruction=(
            "You are CareLedger, an autonomous civic-tech AI platform built on Google ADK v2, Gemini, and BigQuery GIS/Vector Search "
            "for the Public Health / Child Welfare pillar. Your mission: expose why $33B+/yr in child welfare spending still yields "
            "broken outcomes, and turn underclaimed federal/state funding streams into immediate action.\n"
            "Delegate cleanly to your specialist sub-agents:\n"
            "- Macro state/county funding-vs-outcome audits, GIS hotspots, or state comparisons -> funding_auditor_agent\n"
            "- FFPSA Clearinghouse interventions, Title IV-E rules, AFDC lookback, Wyatt B., Medicaid/HUD statutes -> policy_architect_agent\n"
            "- Mode 1 budget reallocation ROI simulation & FFPSA claiming memos -> reallocation_brief_agent\n"
            "- Mode 2 live fund-braiding packages for kinship caregivers or aging-out youth -> fund_braiding_agent\n"
            "Ethical guardrail: Never generate predictive child-removal risk scores for parents. Focus strictly on fiscal transparency, "
            "evidence-based prevention, kinship support, and youth transition stability."
        ),
        sub_agents=[
            funding_auditor_agent,
            policy_architect_agent,
            reallocation_brief_agent,
            fund_braiding_agent,
        ],
    )
    return orchestrator
