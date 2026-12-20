# CareLedger — Follow the Funds. Fix Foster Care.

> **Google Cloud Agents for Impact Digital Hackathon (Phase III: Jan–Mar 2027)**  
> **Live Cloud Run Demo:** https://careledger-102253373633.us-central1.run.app  
> **Vertex AI Agent Engine:** `projects/102253373633/locations/us-central1/reasoningEngines/5698330886257246208`  
> **Pillar:** Public Health (Child & Adolescent Health Equity / Trauma Prevention)  
> **Stack:** Google ADK v2 (`google-adk 2.17`) · Gemini (`gemini-3.5-flash-lite`) · BigQuery GIS (`ST_DISTANCE`) & `VECTOR_SEARCH` (`gemini-embedding-001`) · Cloud Run · Vertex AI Agent Engine

### Live Cloud Run Dashboard (`Backend: BigQuery GIS` + `ADK v2 Live`)

![CareLedger Live Cloud Run Dashboard](docs/screenshots/dashboard_cloud_run.png)

### System Architecture

![CareLedger System Architecture](docs/architecture.svg)

---

## Why CareLedger?

More than **\$33B/year** flows through US federal, state, and local child welfare systems — yet children still bounce through emergency hotels, distant group homes, and school disruptions, and ~19,000 youth age out into severe homelessness and healthcare cliffs each year.

**The breakage isn't just a shortage of money — it's a funding-architecture and visibility failure:**
- Open-ended **Title IV-E** dollars have historically rewarded reactive removal and costly congregate care (\$6,000–\$15,000+/month) while underfunding upfront kinship support and prevention.
- Billions in **Family First Prevention Services Act (FFPSA)** 50% federal match, **Chafee / ETV** aging-out funds, **HUD Foster Youth to Independence (FYI)** vouchers, **TANF child-only grants**, and **Medicaid EPSDT** go underclaimed across siloed agencies.

**CareLedger** connects real public funding ledgers (`USAspending.gov`) directly to child welfare outcomes (`HHS AFCARS`), spatial health/vulnerability layers (`CDC SVI`, `SAMHSA` behavioral health clinics), and federal policy/evidence catalogs (`HHS Title IV-E Prevention Services Clearinghouse`) inside **BigQuery GIS + Vector Search**, orchestrated by a **Google ADK v2 multi-agent swarm**.

---

## Dual-Layer Architecture (PNW $\rightarrow$ US)

1. **Mode 1 — Macro Funding-to-Outcome Auditor & Reallocation Copilot (All 50 States + DC, PNW Spotlight)**
   - Exposes every state's **Dollar-to-Stability Gap** (total federal obligations & spend per child vs. congregate care %, placement instability, kinship rate, and aging-out exits).
   - Default spotlight on **Oregon & PNW** (*Wyatt B. v. Kotek* federal reform benchmarks, county-level GIS drill-down, and Washington's AFCARS reporting-gap flag), with one-click national comparisons for **California (#1 volume)**, **Texas (*M.D. v. Abbott*)**, and **West Virginia (#1 per-capita strain)**.
   - Simulates shifting crisis/congregate dollars into **FFPSA Clearinghouse** evidence-based prevention & kinship support (with 50% federal Title IV-E reimbursement) and drafts cited claiming memos.

2. **Mode 2 — Micro Live Fund-Braiding Navigator (Kinship Families & Aging-Out Youth 16–26)**
   - Zoom into any high-gap county to assemble a **stacked, already-funded benefit & grant package** for:
     - **Kinship Caregivers** preventing foster entry (Title IV-E Kinship Navigator, TANF Child-Only, FFPSA in-home prevention, Medicaid EPSDT, WIC/SNAP/childcare).
     - **Aging-Out Youth (16–26)** crossing the transition cliff (Extended Foster Care to 21, Chafee Independence grants, ETV \$5,000/yr college voucher, HUD FYI housing voucher, ACA Medicaid-to-26).

---

## Multi-Agent ADK v2 Swarm (`careledger_agent`)

```mermaid
flowchart TD
    U[User / Dashboard / ADK Web] --> R[careledger_orchestrator]
    R --> A1[funding_auditor_agent\nBigQuery SQL & GIS Hotspots]
    R --> A2[policy_architect_agent\nBigQuery Vector Search: FFPSA & Policy RAG]
    R --> A3[reallocation_brief_agent\nMode 1 ROI & Claiming Memo]
    R --> A4[fund_braiding_agent\nMode 2 Kinship & Aging-Out Packages]
```

---

## Quickstart (`uv`)

```bash
source $HOME/.local/bin/env
cd ~/GeminiProjects/careledger
cp .env.example .env

# 1. Install dependencies
uv sync

# 2. Bootstrap local SQLite GIS/semantic database (optionally fetching live USAspending.gov data)
uv run python scripts/bootstrap_data.py

# 3. Launch the dual-mode GIS web dashboard (http://localhost:8080)
uv run uvicorn careledger.web.app:app --reload --port 8080

# 4. Or inspect the ADK v2 multi-agent swarm directly via ADK Web UI
uv run adk web .
```

## Deploying to Google Cloud

1. **One-command BigQuery GIS + Cloud Run deployment:**
   ```bash
   GOOGLE_CLOUD_PROJECT=<your-gcp-project> GOOGLE_API_KEY=<your-key> bash scripts/deploy_cloud_run.sh
   ```
2. **Enable BigQuery Vector Search embeddings (`ML.GENERATE_EMBEDDING` + `VECTOR_SEARCH`):**
   ```bash
   BIGQUERY_PROJECT=<your-gcp-project> uv run python scripts/deploy_bigquery.py --with-embeddings
   ```
3. **Deploy ADK Root Agent to Vertex AI Agent Engine:**
   ```bash
   gcloud auth application-default login
   GOOGLE_CLOUD_PROJECT=<your-gcp-project> uv run python scripts/deploy_agent_engine.py
   ```

See [docs/WHAT_WHY_HOW_USAGE.md](docs/WHAT_WHY_HOW_USAGE.md) for the full **What, Why, How & Usage Guide** (dashboard walkthrough, `curl` API examples, local dev, and GCP deploy), and [docs/SUBMISSION_KIT.md](docs/SUBMISSION_KIT.md) for the hackathon pitch & 2.5-minute demo video script.
