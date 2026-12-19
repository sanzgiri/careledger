"""Async ADK v2 Runner wrapper with deterministic tool-backed local fallback."""

from __future__ import annotations

import logging
import re
from typing import Any

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from careledger.agents.swarm import build_careledger_swarm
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

APP_NAME = "careledger"

_SESSION_SERVICE = InMemorySessionService()
_RUNNER: Runner | None = None


def get_runner() -> Runner:
    global _RUNNER
    if _RUNNER is None:
        root_agent = build_careledger_swarm()
        _RUNNER = Runner(
            app_name=APP_NAME,
            agent=root_agent,
            session_service=_SESSION_SERVICE,
            auto_create_session=True,
        )
    return _RUNNER


_STATE_CODES = {
    "oregon": "OR", "washington": "WA", "idaho": "ID", "california": "CA",
    "texas": "TX", "west virginia": "WV", "florida": "FL", "new york": "NY",
    "ohio": "OH", "alaska": "AK", "montana": "MT", "kansas": "KS",
}


def _extract_state(msg: str, default: str = "OR") -> str:
    low = msg.lower()
    for name, code in _STATE_CODES.items():
        if name in low:
            return code
    m = re.search(r"\b(OR|WA|ID|CA|TX|WV|FL|NY|OH|AK|MT|KS)\b", msg)
    return m.group(1) if m else default


def _deterministic_tool_response(message: str, state_code: str | None = None, mode: str = "auto") -> dict[str, Any]:
    """Run real CareLedger tools directly when GOOGLE_API_KEY / Vertex AI is not yet configured."""
    low = message.lower()
    st = (state_code or _extract_state(message, "OR")).upper()
    tools_used: list[str] = []

    if mode == "braid" or any(k in low for k in ("kinship", "grandmother", "grandparent", "aging out", "aging-out", "18", "braid", "voucher", "fyi", "chafee", "etv")):
        persona = "aging_out_youth" if any(k in low for k in ("aging", "18", "19", "20", "youth", "college", "fyi", "chafee", "homeless")) else "kinship_caregiver"
        pkg = braid_funding_package(persona=persona, state_code=st)
        tools_used.append("braid_funding_package")
        lines = [
            f"### Mode 2 Fund-Braiding Package — {pkg['county_name']}, {pkg['state_name']} (`{persona.replace('_', ' ').title()}`)",
            f"- **Total Annual Already-Funded Support Unlocked:** **${pkg['total_annual_funding_unlocked_usd']:,.0f}/yr**",
            f"- **Estimated Reactive Crisis Cost Avoided:** **${pkg['estimated_crisis_cost_avoided_usd']:,.0f}/yr**",
            "",
            "#### Stacked Funding Streams",
        ]
        for s in pkg["braided_funding_streams"]:
            lines.append(
                f"- **{s['program']}** (`{s['assistance_listing']}`) — **${s['estimated_annual_value_usd']:,.0f}/yr**  \n"
                f"  _{s['why_eligible']}_ ({s['citation']})"
            )
        if pkg["nearest_gis_providers"]:
            lines.append("")
            lines.append("#### Nearest GIS-Matched Support Hubs")
            for p in pkg["nearest_gis_providers"][:3]:
                lines.append(f"- **{p['name']}** ({p['city']}, {p['distance_km']} km) — {p['funding_streams']}")
        return {
            "reply": "\n".join(lines),
            "engine": "deterministic_tool_mode",
            "tools_used": tools_used,
            "data": pkg,
        }

    if any(k in low for k in ("simulat", "reallocat", "shift", "roi", "memo", "brief", "divert")):
        sim = simulate_budget_reallocation(state_code=st, shift_congregate_pct=25.0)
        tools_used.append("simulate_budget_reallocation")
        imp = sim["projected_impact"]
        lines = [
            f"### Mode 1 FFPSA Reallocation Brief — {sim['state_name']} (25% Congregate Diversion)",
            f"- **Children Diverted from Congregate/Hotel Care:** **{imp['children_diverted_from_congregate_care']:,}**",
            f"- **At-Risk Families Served Upstream (3x Prevention Reach):** **{imp['at_risk_families_served_upstream']:,}**",
            f"- **NEW 50% Federal Title IV-E FFPSA Match Unlocked (AFDC-Delinked):** **${imp['new_federal_title_ive_ffpsa_match_usd']:,.0f}/yr**",
            f"- **Net Reinvestable Taxpayer Savings:** **${imp['net_annual_savings_reinvestable_usd']:,.0f}/yr** (`{imp['state_roi_multiple']}x` state ROI)",
            "",
            "#### Top Clearinghouse Interventions Matched",
        ]
        for p in sim["recommended_clearinghouse_interventions"]:
            lines.append(f"- **{p['title']}** ({p['rating']} · {p['federal_match_pct']:.0f}% Federal Match · ~${p['est_annual_cost_per_child_usd']:,.0f}/child) — {p['citation']}")
        return {
            "reply": "\n".join(lines),
            "engine": "deterministic_tool_mode",
            "tools_used": tools_used,
            "data": sim,
        }

    if any(k in low for k in ("compare", "versus", "benchmark", "top states")):
        comp = compare_states(["OR", "WA", "CA", "TX", "WV"])
        tools_used.append("compare_states")
        lines = ["### Multi-State Funding-vs-Outcome Comparison (PNW & National Benchmarks)", ""]
        for r in comp["states"]:
            lines.append(
                f"- **{r['state_name']} ({r['state_code']})**: Gap Score **{r['dollar_to_stability_gap_score']}/100** · "
                f"{r['foster_care_population']:,} kids · ${r['spend_per_child_usd']:,.0f}/child · "
                f"Congregate {r['congregate_care_pct']}% · Kinship {r['kinship_placement_pct']}% · "
                f"Unclaimed FFPSA est. **${r['unclaimed_ffpsa_est_usd']/1e6:.1f}M**"
            )
        return {
            "reply": "\n".join(lines),
            "engine": "deterministic_tool_mode",
            "tools_used": tools_used,
            "data": comp,
        }

    if any(k in low for k in ("ffpsa", "clearinghouse", "afdc", "wyatt", "policy", "statute", "epsdt")) and not any(k in low for k in ("audit", "hotspot", "county")):
        pol = search_ffpsa_clearinghouse(query=message, state_code=st, top_k=4)
        tools_used.append("search_ffpsa_clearinghouse")
        lines = [f"### FFPSA Clearinghouse & Statutory Match ({st})", ""]
        for d in pol["results"]:
            lines.append(f"- **{d['title']}** ({d['clearinghouse_rating']} · {d['federal_match_pct']:.0f}% match)  \n  {d['summary']}  \n  *Citation:* {d['citation']}")
        return {
            "reply": "\n".join(lines),
            "engine": "deterministic_tool_mode",
            "tools_used": tools_used,
            "data": pol,
        }

    # Default: State Audit + County GIS Hotspots
    audit = query_state_funding_audit(state_code=st, top_n=1)
    hotspots = query_county_gis_hotspots(state_code=st, limit=4)
    tools_used.extend(["query_state_funding_audit", "query_county_gis_hotspots"])
    s = audit["states"][0]
    lines = [
        f"### CareLedger Macro Audit — {s['state_name']} ({s['state_code']})",
        f"- **Dollar-to-Stability Gap Score:** **{s['dollar_to_stability_gap_score']}/100** | **Foster Care Pop:** {s['foster_care_population']:,} ({s['rate_per_1000_children']}/1k children)",
        f"- **Annual System Spend:** **${s['total_system_spend_usd']/1e6:.1f}M** (${s['spend_per_child_usd']:,.0f}/child) | **Unclaimed FFPSA Est:** **${s['unclaimed_ffpsa_est_usd']/1e6:.1f}M**",
        f"- **Stability Metrics:** Congregate Care `{s['congregate_care_pct']}%` · Kinship `{s['kinship_placement_pct']}%` · Aging Out `{s['aging_out_annual']:,}/yr`",
    ]
    if s.get("court_oversight_case"):
        lines.append(f"- **Court Oversight:** {s['court_oversight_case']}")
    if hotspots["counties"]:
        lines.append("")
        lines.append("#### Highest-Priority County GIS Hotspots")
        for c in hotspots["counties"][:3]:
            lines.append(f"- **{c['county_name']}** (Priority `{c['priority_score']}` · SVI `{c['cdc_svi_score']}` · Bed Deficit `{c['foster_bed_deficit']}`) — {c['key_gap_summary']}")
    return {
        "reply": "\n".join(lines),
        "engine": "deterministic_tool_mode",
        "tools_used": tools_used,
        "data": {"state": s, "counties": hotspots["counties"]},
    }


async def run_careledger_chat(
    message: str,
    user_id: str = "demo_user",
    session_id: str = "default_session",
    state_code: str | None = None,
    mode: str = "auto",
) -> dict[str, Any]:
    """Execute a turn against the CareLedger ADK v2 swarm (or deterministic tool fallback if unconfigured)."""
    settings = get_settings()
    if not settings.llm_configured:
        res = _deterministic_tool_response(message, state_code=state_code, mode=mode)
        res["note"] = "Running in live local tool mode (no GOOGLE_API_KEY set). Add GOOGLE_API_KEY in .env for full Gemini ADK v2 multi-agent synthesis."
        return res

    runner = get_runner()
    enriched_prompt = message
    if state_code:
        enriched_prompt = f"[Active Context: state={state_code.upper()}, mode={mode}] {message}"

    user_content = types.Content(role="user", parts=[types.Part(text=enriched_prompt)])
    final_chunks: list[str] = []
    agents_seen: list[str] = []

    try:
        async for event in runner.run_async(
            user_id=user_id,
            session_id=session_id,
            new_message=user_content,
        ):
            author = getattr(event, "author", None)
            if author and author not in agents_seen:
                agents_seen.append(author)
            content = getattr(event, "content", None)
            if content and getattr(content, "parts", None):
                for part in content.parts:
                    text = getattr(part, "text", None)
                    if text:
                        final_chunks.append(text)

        reply = "\n".join(final_chunks).strip()
        if not reply:
            return _deterministic_tool_response(message, state_code=state_code, mode=mode)

        return {
            "reply": reply,
            "engine": f"adk_v2 ({settings.gemini_model})",
            "agents_invoked": agents_seen,
        }
    except Exception as exc:  # noqa: BLE001
        logger.warning("ADK v2 live LLM call failed (%s); falling back to deterministic tool mode.", exc)
        res = _deterministic_tool_response(message, state_code=state_code, mode=mode)
        res["note"] = f"Live Gemini call fell back to local tool mode: {exc}"
        return res
