# CareLedger — What, Why, How & Usage Guide

> **Follow the Funds. Fix Foster Care.**  
> Google Cloud Agents for Impact Digital Hackathon (Phase III: Jan–Mar 2027) · **Pillar:** Public Health (Child & Adolescent Health Equity / Trauma Prevention)

---

## Quick Links

- **Live Web App (Google Cloud Run):** https://careledger-102253373633.us-central1.run.app
- **Vertex AI Agent Engine Playground:** https://console.cloud.google.com/vertex-ai/agents/agent-engines/locations/us-central1/agent-engines/5698330886257246208/playground?project=102253373633
- **Interactive API Docs (Swagger UI):** https://careledger-102253373633.us-central1.run.app/docs
- **Live Health & BigQuery Status:** https://careledger-102253373633.us-central1.run.app/api/health
- **Public GitHub Repository:** https://github.com/sanzgiri/careledger
- **System Architecture Diagram:** [docs/architecture.svg](architecture.svg)
- **Hackathon Submission & Demo Video Kit:** [docs/SUBMISSION_KIT.md](SUBMISSION_KIT.md)
- **Local Dev URL (when running locally):** `http://127.0.0.1:8081` (or `:8080`)

---

## 1. WHAT Is CareLedger?

**CareLedger** is a dual-layer autonomous agentic AI platform built with **Google ADK v2**, **Gemini (`gemini-3.5-flash-lite`)**, and **BigQuery GIS & Vector Search**. It connects federal child welfare spending directly to child stability outcomes across **all 50 US states + DC** (with a deep-dive spotlight on the **Pacific Northwest — Oregon, Washington, Idaho** — plus national crisis benchmarks in **California, Texas, and West Virginia**).

It operates in two synchronized modes over the same BigQuery data layer:
1. **Mode 1 — Macro Funding-vs-Outcome Auditor & FFPSA ROI Copilot (Agency / Policy Level):**
   - Scores every state's **Dollar-to-Stability Gap (0–100)** by joining live federal funding ledgers with congregate-care rates, placement churn, kinship share, and unclaimed federal prevention matching funds.
   - Simulates diverting reactive congregate/hotel spending upstream into evidence-based **FFPSA Clearinghouse** interventions and exports a cited **Executive FFPSA Claiming Memo (.md / PDF)**.
2. **Mode 2 — Micro Live Fund-Braiding Copilot (Kinship Families & Aging-Out Youth 16–26):**
   - Drills into any high-vulnerability county to unlock **\$47,895+–\$60,000+/year** in stacked, *already-funded* federal and state benefits (TANF Child-Only, Title IV-E KinGAP, FFPSA in-home prevention, Medicaid EPSDT, Extended Foster Care, HUD FYI housing vouchers, Chafee, ETV \$5,000/yr, ACA Medicaid-to-26).
   - Matches families and youth via **BigQuery GIS (`ST_DISTANCE`)** to the nearest Kinship Navigator, SAMHSA trauma clinic, HUD FYI housing desk, or Independent Living hub, and exports a printable **30/60/90-day Handoff Packet**.

---

## 2. WHY Does CareLedger Matter?

More than **\$33B/year** flows through US federal, state, and local child welfare systems — yet over **354,000 children** remain in foster care, thousands are placed in emergency hotels or distant group homes, and **~21,000+ youth age out every year** into homelessness and healthcare cliffs.

The system isn't broken solely from a lack of money — it suffers from a **funding-architecture and visibility failure**:
- **Perverse Reactive Incentives & the 1996 AFDC Lookback:** Traditional Title IV-E foster care reimbursement is tied to an unindexed 1996 welfare income threshold (eroding federal coverage to <40% of kids in care) and historically paid out *after* a child was removed into costly congregate care (\$100k+/yr).
- **Hundreds of Millions Left on the Table:** Under the **Family First Prevention Services Act (FFPSA)**, Congress **delinked the 1996 AFDC lookback** for evidence-based prevention services — unlocking **50% uncapped federal Title IV-E matching** for foster-care candidates. Yet states routinely underclaim FFPSA, KinGAP, Chafee, ETV, and on-demand HUD FYI vouchers because rules are trapped across siloed agencies and dense PDFs.
- **Urgent Real-World Case Study (Oregon & PNW):** Oregon is under a 10–12 year federal class-action reform settlement (***Wyatt B. v. Kotek***, May 2024) overseen by an independent Neutral Expert, facing intense fiscal pressure to eliminate hotel/office stays and deliver rapid behavioral health assessments. Neighboring Washington has experienced intermittent federal AFCARS reporting gaps — which CareLedger surfaces transparently as a data-accountability alert.

### Ethical Guardrail
CareLedger **explicitly avoids predictive "child removal risk scoring"** of families (historically plagued by racial and socioeconomic bias). It uses **100% public, zero-PII datasets** focused strictly on fiscal accountability, upstream family stabilization, kinship support, and aging-out transition stability.

---

## 3. HOW Does CareLedger Work?

![CareLedger System Architecture](architecture.svg)

| Layer | Technology & Datasets | What It Does |
| :--- | :--- | :--- |
| **1. Open Public Data** | `USAspending.gov` API v2 (live FY2025 Assistance Listings `93.658`, `93.645`, `93.556`, `93.674`, `93.599`, `93.090`), HHS `AFCARS`, `CDC/ATSDR SVI`, `SAMHSA` clinics, HHS `FFPSA Clearinghouse` | Provides 100% public fiscal, outcome, spatial vulnerability, and statutory policy data across 51 US jurisdictions + 28 spotlight counties + 22 spatial care hubs. |
| **2. BigQuery GIS & Vector Search** | `harvestbridge-food-equity.careledger` (`GEOGRAPHY` `ST_GEOGPOINT`, `ST_DISTANCE`, `ST_DWITHIN`, `v_county_provider_proximity`, live `VECTOR_SEARCH` via `ML.GENERATE_EMBEDDING` + `gemini-embedding-001` on `us.vertex_ai_conn`) + automatic local SQLite mirror | Computes Dollar-to-Stability Gap scores, performs spatial county-to-provider proximity joins, and retrieves Clearinghouse-rated interventions & statutory citations via cosine vector search. |
| **3. Google ADK v2 Multi-Agent Swarm** | `google-adk 2.17.1` + `gemini-3.5-flash-lite` (`careledger_orchestrator` $\rightarrow$ `funding_auditor_agent` [+ native `BigQueryToolset`], `policy_architect_agent`, `reallocation_brief_agent`, `fund_braiding_agent`) | Routes natural-language questions to specialized agents grounded in deterministic BigQuery/GIS/policy tools — zero hallucinated dollar figures. |
| **4. Web App & Cloud Deployment** | FastAPI + Leaflet dark-mode OpenStreetMap UI, deployed on **Google Cloud Run** (`us-central1`) with optional **Vertex AI Agent Engine** deployment (`scripts/deploy_agent_engine.py`) | Serves both an interactive visual map/simulator and live multi-agent chat + downloadable Markdown/PDF memos & handoff packets. |

---

## 4. Usage Guide

### A. Using the Live Web Dashboard
Open **https://careledger-102253373633.us-central1.run.app**:

1. **Check the Live Cloud Status Pills (Top Right):**
   - Confirm **`Backend: BigQuery GIS`** and **`ADK v2 Live (gemini-3.5-flash-lite)`** are active.
2. **Explore the Geographic Presets & Interactive GIS Map:**
   - Use the spotlight buttons (**PNW Spotlight**, **Oregon (Wyatt B.)**, **California (#1 Volume)**, **Texas (M.D. v. Abbott)**, **West Virginia (#1 Per-Capita)**, **All 50 States + DC**).
   - Click any state circle (sized by foster population, colored green $\rightarrow$ crimson by Gap Score) or any cyan county hotspot pin to drill down.
   - Click any row in **PNW vs. National Crisis Benchmarks** to jump straight to that state.
3. **Mode 1 — Macro Auditor & FFPSA ROI Simulator:**
   - Review the state's audit card (spend/child, congregate vs. kinship %, unclaimed FFPSA estimate, federal court oversight alerts).
   - Drag the **Divert Congregate / Hotel Care Upstream** slider (`5%–60%`) and switch **Reinvestment Focus** (`Balanced`, `Kinship`, `Behavioral Health`, `Substance Use`) to recalculate:
     - Children diverted & 3x at-risk families served upstream
     - **NEW 50% Federal Title IV-E FFPSA Match** unlocked (AFDC-delinked)
     - Net reinvestable taxpayer savings & matched Clearinghouse programs
   - Click **Download FFPSA Claiming Memo (.md)** or **Print / Save Memo as PDF** to export an agency-ready brief.
   - Use **FFPSA Clearinghouse & Policy Vector Search** to query any statute (e.g., `1996 AFDC lookback`, `KinGAP`, `HUD FYI`, `Wyatt B.`).
4. **Mode 2 — Micro Live Fund-Braiding Copilot:**
   - Switch to **Mode 2** (or click any County GIS Hotspot card on the left to jump directly into that county).
   - Pick a persona: **Kinship Caregiver** (e.g., grandparent taking in siblings ages `7, 11`) or **Aging-Out Youth (16–26)** (e.g., age `18` facing housing/healthcare cliff).
   - Choose State, County, Ages, and toggles (Housing / College-Trade Training) $\rightarrow$ click **Unlock Braided Funding Package**.
   - Inspect the stacked federal/state funding total, CFDA citations, nearest GIS-matched support hubs (`km` distance + phone), and 4-stage action checklist.
   - Click **Download Handoff Packet (.md)** or **Print / Save Packet as PDF**.
5. **Inspect BigQuery SQL & Data Provenance:**
   - Expand **BigQuery GIS / Vector Search SQL & Data Provenance** on the left column to see the exact `ST_DISTANCE` / `ST_DWITHIN` and `VECTOR_SEARCH` SQL queries and public dataset provenance for the active state.
6. **Chat with the Live ADK v2 Multi-Agent Swarm:**
   - Switch to the **ADK v2 Multi-Agent Swarm** tab.
   - Click any quick-prompt chip (e.g., *"Audit Oregon (Wyatt B.)"*, *"Texas 25% FFPSA ROI Brief"*, *"Braid Funds: 18yo Aging Out (OR)"*) or type your own question to watch `careledger_orchestrator` delegate to its specialist agents live on Gemini.

---

### B. Using the REST API Directly

Explore interactively at **https://careledger-102253373633.us-central1.run.app/docs** or via `curl`:

```bash
BASE="https://careledger-102253373633.us-central1.run.app"

# 1. Health & BigQuery GIS status
curl -s "$BASE/api/health" | python3 -m json.tool

# 2. Compare PNW vs. national benchmark states
curl -s "$BASE/api/compare?codes=OR,WA,CA,TX,WV" | python3 -m json.tool

# 3. Simulate 30% congregate care diversion in Oregon (Mode 1)
curl -s -X POST "$BASE/api/simulate" \
  -H "Content-Type: application/json" \
  -d '{"state_code":"OR","shift_congregate_pct":30,"target_focus":"balanced"}' | python3 -m json.tool

# 4. Braid already-funded benefits for an 18yo aging out in Multnomah County, OR (Mode 2)
curl -s -X POST "$BASE/api/braid" \
  -H "Content-Type: application/json" \
  -d '{"persona":"aging_out_youth","state_code":"OR","county_name":"Multnomah County","child_ages":[18],"housing_risk":true,"attending_college_or_training":true}' | python3 -m json.tool

# 5. Query the live ADK v2 multi-agent swarm
curl -s -X POST "$BASE/api/chat" \
  -H "Content-Type: application/json" \
  -d '{"message":"Audit Oregon foster care under Wyatt B. and list top 3 county hotspots","state_code":"OR"}' | python3 -m json.tool
```

---

### C. Running Locally (`uv` & ADK Web Inspector)

```bash
source $HOME/.local/bin/env
cd ~/GeminiProjects/careledger
cp .env.example .env   # add GOOGLE_API_KEY (and optional BIGQUERY_PROJECT)

# Install dependencies
uv sync

# Pull live FY2025 USAspending.gov obligations into local SQLite GIS mirror
uv run python scripts/bootstrap_data.py --live

# Run the FastAPI + GIS dashboard locally
uv run uvicorn careledger.web.app:app --reload --port 8081

# Or open Google ADK's built-in multi-agent visual inspector
uv run adk web .

# Run full unit & API test suite (11 tests)
uv run pytest -v
```

---

### D. Redeploying to Google Cloud

```bash
# 1. One-command BigQuery GIS + Cloud Run deploy
GOOGLE_CLOUD_PROJECT=<your-gcp-project> \
GOOGLE_API_KEY=<your-gemini-api-key> \
bash scripts/deploy_cloud_run.sh

# 2. (Optional) Populate BigQuery Vector Search embeddings
BIGQUERY_PROJECT=<your-gcp-project> uv run python scripts/deploy_bigquery.py --with-embeddings

# 3. (Optional) Deploy root_agent to Vertex AI Agent Engine
gcloud auth application-default login
GOOGLE_CLOUD_PROJECT=harvestbridge-food-equity uv run python scripts/deploy_agent_engine.py
```
