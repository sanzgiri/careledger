# CareLedger — Hackathon Submission Kit

> **Event:** Google Cloud Agents for Impact Digital Hackathon (Phase III: Jan–Mar 2027)  
> **Official Pillar:** Public Health (Child & Adolescent Health Equity / Trauma Prevention)  
> **Project Name:** **CareLedger** — *Follow the Funds. Fix Foster Care.*  
> **Live Cloud Run URL:** https://careledger-102253373633.us-central1.run.app  
> **Vertex AI Agent Engine:** `projects/102253373633/locations/us-central1/reasoningEngines/5698330886257246208`  
> **Public GitHub Repo:** https://github.com/sanzgiri/careledger

---

## 1. Elevator Pitch (Copy-Paste Ready)

Over **\$33B/year** flows through US federal, state, and local child welfare systems — yet more than **354,000 children** remain in foster care, thousands bounce between emergency hotels and distant group homes, and over **21,000 youth** age out each year into homelessness and healthcare cliffs.

The crisis isn't just a shortage of money — it's a **funding-architecture and visibility failure**. Open-ended federal **Title IV-E** dollars have historically funded reactive removals while hundreds of millions in **Family First Prevention Services Act (FFPSA)** 50% matching funds (delinked from the outdated 1996 AFDC lookback), **KinGAP**, **TANF Child-Only**, **Chafee/ETV**, **HUD FYI vouchers**, and **Medicaid EPSDT / Medicaid-to-26** go underclaimed across siloed agencies.

**CareLedger** is a dual-layer autonomous agentic AI platform built with **Google ADK v2 (`google-adk 2.17`)**, **Gemini (`gemini-3.5-flash-lite`)**, and **BigQuery GIS & Vector Search**:
1. **Mode 1 — Macro Funding-to-Outcome Auditor & FFPSA ROI Copilot (All 50 States + DC, PNW Spotlight):** Connects live FY2025 `USAspending.gov` federal obligations with `HHS AFCARS` outcomes, `CDC SVI`, and `SAMHSA` behavioral health density to expose every state's **Dollar-to-Stability Gap**, simulate diverting congregate/hotel spending upstream into 50% federally matched FFPSA programs, and export a cited **Executive FFPSA Claiming Memo**.
2. **Mode 2 — Micro Live Fund-Braiding Copilot (Kinship Caregivers & Aging-Out Youth 16–26):** Drills into any high-SVI county to assemble an immediate, cited **\$47,895+–\$60,000+/yr** stacked funding package from already-allocated federal/state programs, paired with nearest GIS-matched support hubs (`ST_DISTANCE`) and a printable **30/60/90-day Handoff Packet**.

**Ethical Guardrail:** CareLedger explicitly refuses predictive "child removal risk scoring" (which historically encodes racial and socioeconomic bias). It focuses strictly on fiscal transparency, upstream prevention, kinship stabilization, and youth transition access using 100% public, zero-PII data.

---

## 2. 2.5-Minute Demo Video Script (Beat-by-Beat)

| Time | On Screen | Narration / Key Points |
| :--- | :--- | :--- |
| **0:00 – 0:25** | CareLedger top KPI strip + dark-mode GIS map (`PNW Spotlight`) | *"Every year, billions of federal and state dollars flow into US foster care—yet kids still sleep in hotels and 21,000+ youth age out into homelessness. Why? Reactive Title IV-E rules reward removals while hundreds of millions in upstream prevention and youth vouchers go unclaimed. Meet **CareLedger**—built with Google ADK v2, Gemini, and BigQuery GIS/Vector Search."* |
| **0:25 – 0:55** | Mode 1: Click **Oregon (Wyatt B.)**, show `USAspending.gov Live` provenance drawer, compare with **Texas** & **West Virginia** | *"CareLedger pulls live FY2025 federal obligations from `USAspending.gov` across all 50 states + DC and joins them with HHS AFCARS outcomes, CDC SVI, and SAMHSA clinics. Look at Oregon—under federal court oversight in *Wyatt B. v. Kotek*—spending \$72k+ per child while leaving an estimated \$18.1M in FFPSA prevention matching funds on the table. Click Texas or West Virginia and the exact same engine scales nationwide."* |
| **0:55 – 1:25** | Drag **Congregate Diversion Slider** `25% -> 50%`, click **Download FFPSA Claiming Memo (.md)** | *"Now watch Mode 1 turn data into fiscal action. Shifting congregate care upstream into HHS Clearinghouse Well-Supported interventions like Homebuilders, MST, and Kinship Navigators bypasses the 1996 AFDC lookback—unlocking uncapped 50% federal Title IV-E matching and millions in reinvestable taxpayer savings. One click exports a director-ready Claiming Memo with statutory citations."* |
| **1:25 – 2:00** | Click **Multnomah County** hotspot $\rightarrow$ Mode 2: Toggle **Aging-Out Youth (16–26)** $\rightarrow$ Click **Download Handoff Packet** | *"Now zoom from macro policy to a single human life. In Mode 2, an 18-year-old aging out in Oregon faces an immediate rent and healthcare cliff. CareLedger braids five already-funded federal and state streams—Extended Foster Care, an on-demand HUD FYI housing voucher, Chafee deposit funds, ETV + Pell + Oregon Tuition Waiver, and ACA Medicaid-to-26—unlocking **\$47,895/year** in existing support, matched via BigQuery GIS `ST_DISTANCE` to the nearest local housing and ILP hubs."* |
| **2:00 – 2:30** | Switch to **ADK v2 Multi-Agent Swarm** tab, click `"Audit Oregon (Wyatt B.)"` showing live `adk_v2 (gemini-3.5-flash-lite)` delegation | *"Under the hood, a 5-agent Google ADK v2 swarm—an Orchestrator delegating to Funding Auditor, Policy Architect, Reallocation Brief, and Fund-Braiding specialists—powers real-time queries over BigQuery GIS and Vector Search, deployable straight to Cloud Run and Vertex AI Agent Engine. **CareLedger: Follow the funds. Fix foster care.**"* |

---

## 3. Publish to GitHub & Deploy to Google Cloud

```bash
# 1. Push to a public GitHub repository
cd ~/GeminiProjects/careledger
git remote add origin https://github.com/<your-username>/careledger.git
git push -u origin main

# 2. Deploy BigQuery GIS + Cloud Run (requires gcloud CLI + GCP project)
GOOGLE_CLOUD_PROJECT=<your-gcp-project> \
GOOGLE_API_KEY=<your-gemini-api-key> \
bash scripts/deploy_cloud_run.sh

# 3. (Optional) Populate BigQuery Vector Search embeddings & deploy to Vertex AI Agent Engine
BIGQUERY_PROJECT=<your-gcp-project> uv run python scripts/deploy_bigquery.py --with-embeddings
GOOGLE_CLOUD_PROJECT=<your-gcp-project> VERTEX_STAGING_BUCKET=gs://<your-bucket> \
  uv run python scripts/deploy_agent_engine.py
```
