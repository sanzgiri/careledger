/* CareLedger Interactive Dual-Mode GIS Dashboard */

const state = {
  allStates: [],
  counties: [],
  activeState: "OR",
  activePreset: "PNW",
  activePersona: "kinship_caregiver",
  map: null,
  markersLayer: null,
};

const fmtMoney = (n) => {
  if (n >= 1e9) return `$${(n / 1e9).toFixed(2)}B`;
  if (n >= 1e6) return `$${(n / 1e6).toFixed(1)}M`;
  return `$${Math.round(n).toLocaleString()}`;
};
const fmtInt = (n) => Math.round(n).toLocaleString();

function gapColor(score) {
  if (score >= 68) return "#ef4444";
  if (score >= 55) return "#f59e0b";
  return "#10b981";
}

async function fetchJson(url, opts) {
  const res = await fetch(url, opts);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

function initMap() {
  if (typeof L === "undefined") return;
  state.map = L.map("gis-map", { zoomControl: true }).setView([44.6, -119.5], 5);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution: "&copy; OpenStreetMap contributors",
    maxZoom: 14,
  }).addTo(state.map);
  state.markersLayer = L.layerGroup().addTo(state.map);
}

function renderMap() {
  if (!state.map || !state.markersLayer) return;
  state.markersLayer.clearLayers();

  for (const s of state.allStates) {
    const radius = Math.max(6, Math.min(24, Math.sqrt(s.foster_care_population) * 0.13));
    const color = gapColor(s.dollar_to_stability_gap_score);
    const isSelected = s.state_code === state.activeState;
    const circle = L.circleMarker([s.lat, s.lon], {
      radius,
      color: isSelected ? "#ffffff" : color,
      weight: isSelected ? 3 : 1.5,
      fillColor: color,
      fillOpacity: isSelected ? 0.88 : 0.62,
    });
    circle.bindPopup(
      `<strong>${s.state_name} (${s.state_code})</strong><br/>` +
      `Gap Score: <b>${s.dollar_to_stability_gap_score}/100</b><br/>` +
      `Foster Pop: ${fmtInt(s.foster_care_population)} (${s.rate_per_1000_children}/1k)<br/>` +
      `Spend/Child: ${fmtMoney(s.spend_per_child_usd)}<br/>` +
      `Unclaimed FFPSA Est: <b>${fmtMoney(s.unclaimed_ffpsa_est_usd)}</b>`
    );
    circle.on("click", () => selectState(s.state_code));
    circle.addTo(state.markersLayer);
  }

  for (const c of state.counties) {
    const cm = L.circleMarker([c.lat, c.lon], {
      radius: 6,
      color: "#ffffff",
      weight: 1.5,
      fillColor: "#38bdf8",
      fillOpacity: 0.9,
    });
    cm.bindPopup(
      `<strong>${c.county_name}, ${c.state_code}</strong><br/>` +
      `Priority: <b>${c.priority_score}</b> &middot; SVI: ${c.cdc_svi_score}<br/>` +
      `Bed Deficit: ${c.foster_bed_deficit} &middot; Hotel Risk: ${c.hotel_office_stays_risk}<br/>` +
      `<small>${c.key_gap_summary}</small>`
    );
    cm.on("click", () => {
      selectState(c.state_code, c.county_name);
    });
    cm.addTo(state.markersLayer);
  }
}

async function loadHealthAndStates() {
  const [health, statesData, compareData] = await Promise.all([
    fetchJson("/api/health"),
    fetchJson("/api/states?limit=51"),
    fetchJson("/api/compare?codes=OR,WA,CA,TX,WV"),
  ]);

  document.getElementById("backend-pill").textContent =
    health.data_backend === "bigquery" ? "Backend: BigQuery GIS" : "Backend: Local SQLite GIS Mirror";
  document.getElementById("adk-pill").textContent = health.llm_configured
    ? `ADK v2 Live (${health.gemini_model})`
    : "ADK v2 (Tool Mode · Set API Key for Gemini)";

  const ns = health.national_summary;
  document.getElementById("kpi-pop").textContent = fmtInt(ns.total_foster_care_population);
  document.getElementById("kpi-spend").textContent = fmtMoney(ns.total_system_spend_usd);
  document.getElementById("kpi-unclaimed").textContent = fmtMoney(ns.est_unclaimed_ffpsa_usd);
  document.getElementById("kpi-aging").textContent = fmtInt(ns.total_aging_out_annual);
  document.getElementById("kpi-court").textContent = `${ns.states_under_court_oversight} States`;

  state.allStates = statesData.states;

  const optsHtml = [...state.allStates]
    .sort((a, b) => a.state_name.localeCompare(b.state_name))
    .map((s) => `<option value="${s.state_code}">${s.state_name} (${s.state_code})</option>`)
    .join("");
  document.getElementById("state-select").innerHTML = optsHtml;
  document.getElementById("braid-state").innerHTML = optsHtml;

  renderCompareTable(compareData.states);
  await applyPreset("PNW");
}

function renderCompareTable(rows) {
  const tbody = document.querySelector("#compare-table tbody");
  tbody.innerHTML = rows
    .map(
      (r) => `
      <tr data-code="${r.state_code}">
        <td><strong>${r.state_name}</strong> (${r.state_code})</td>
        <td style="color:${gapColor(r.dollar_to_stability_gap_score)};font-weight:700">${r.dollar_to_stability_gap_score}</td>
        <td>${fmtInt(r.foster_care_population)}</td>
        <td>${fmtMoney(r.spend_per_child_usd)}</td>
        <td>${r.congregate_care_pct}%</td>
        <td>${r.kinship_placement_pct}%</td>
        <td style="color:#f59e0b;font-weight:600">${fmtMoney(r.unclaimed_ffpsa_est_usd)}</td>
      </tr>`
    )
    .join("");
  tbody.querySelectorAll("tr").forEach((tr) =>
    tr.addEventListener("click", () => selectState(tr.dataset.code))
  );
}

async function applyPreset(preset) {
  state.activePreset = preset;
  document.querySelectorAll(".preset-btn").forEach((b) =>
    b.classList.toggle("active", b.dataset.preset === preset)
  );

  let countyUrl = "/api/counties?limit=30";
  let focusView = [39.5, -98.35, 4];
  let scopeLabel = "All Spotlight Counties";
  let targetState = state.activeState;

  if (preset === "PNW") {
    countyUrl = "/api/counties?region=PNW&limit=25";
    focusView = [45.0, -119.8, 6];
    scopeLabel = "PNW (OR · WA · ID)";
    targetState = "OR";
  } else if (preset === "OR") {
    countyUrl = "/api/counties?state_code=OR&limit=15";
    focusView = [44.0, -120.5, 6];
    scopeLabel = "Oregon (Wyatt B. Spotlight)";
    targetState = "OR";
  } else if (preset === "CA") {
    countyUrl = "/api/counties?state_code=CA&limit=10";
    focusView = [36.5, -119.4, 6];
    scopeLabel = "California (#1 Volume)";
    targetState = "CA";
  } else if (preset === "TX") {
    countyUrl = "/api/counties?state_code=TX&limit=10";
    focusView = [31.2, -98.5, 6];
    scopeLabel = "Texas (M.D. v. Abbott)";
    targetState = "TX";
  } else if (preset === "WV") {
    countyUrl = "/api/counties?state_code=WV&limit=10";
    focusView = [38.6, -80.8, 7];
    scopeLabel = "West Virginia (#1 Per-Capita)";
    targetState = "WV";
  } else {
    targetState = "OR";
  }

  const cData = await fetchJson(countyUrl);
  state.counties = cData.counties;
  document.getElementById("county-scope-label").textContent = scopeLabel;
  renderCountyList(state.counties);

  if (state.map) state.map.setView([focusView[0], focusView[1]], focusView[2]);
  await selectState(targetState);
}

function renderCountyList(counties) {
  const el = document.getElementById("county-list");
  if (!counties.length) {
    el.innerHTML = `<p class="sub">No county GIS hotspots loaded for this filter — click any state on the map for macro audit.</p>`;
    return;
  }
  el.innerHTML = counties
    .slice(0, 8)
    .map(
      (c) => `
      <div class="county-item" data-state="${c.state_code}" data-county="${c.county_name}">
        <div class="county-top">
          <strong>${c.county_name}, ${c.state_code}</strong>
          <span class="risk-pill risk-${c.hotel_office_stays_risk}">${c.hotel_office_stays_risk}</span>
        </div>
        <div style="font-size:11.5px;color:#cbd5e1">
          Priority <b>${c.priority_score}</b> &middot; SVI <b>${c.cdc_svi_score}</b> &middot; Deficit <b>${c.foster_bed_deficit}</b> beds
        </div>
        <p>${c.key_gap_summary}</p>
      </div>`
    )
    .join("");
  el.querySelectorAll(".county-item").forEach((item) => {
    item.addEventListener("click", () => {
      selectState(item.dataset.state, item.dataset.county);
      switchTab("mode2");
    });
  });
}

async function selectState(code, preferredCounty = null) {
  state.activeState = code;
  document.getElementById("state-select").value = code;
  document.getElementById("braid-state").value = code;

  const s = state.allStates.find((x) => x.state_code === code);
  if (!s) return;

  // Populate Mode 1 Audit Card
  document.getElementById("audit-state-title").textContent = `${s.state_name} (${s.state_code}) — ${s.region}`;
  document.getElementById("audit-state-sub").textContent = `${s.data_source} · FY${s.fiscal_year}`;
  const badge = document.getElementById("audit-gap-badge");
  badge.textContent = `Gap ${s.dollar_to_stability_gap_score}/100`;
  badge.style.color = gapColor(s.dollar_to_stability_gap_score);
  badge.style.borderColor = gapColor(s.dollar_to_stability_gap_score);

  const alerts = [];
  if (s.court_oversight_case) {
    alerts.push(`<div class="alert-banner court"><strong>Federal Court Oversight:</strong> ${s.court_oversight_case}</div>`);
  }
  if (s.data_quality_note) {
    alerts.push(`<div class="alert-banner"><strong>Key Insight:</strong> ${s.data_quality_note}</div>`);
  }
  document.getElementById("audit-alerts").innerHTML = alerts.join("");

  document.getElementById("audit-metrics").innerHTML = `
    <div class="mini-box"><span>Foster Care Pop</span><strong>${fmtInt(s.foster_care_population)} (${s.rate_per_1000_children}/1k)</strong></div>
    <div class="mini-box"><span>Total System Spend</span><strong>${fmtMoney(s.total_system_spend_usd)}</strong></div>
    <div class="mini-box"><span>Spend Per Child</span><strong>${fmtMoney(s.spend_per_child_usd)}</strong></div>
    <div class="mini-box"><span>Congregate / Kinship</span><strong>${s.congregate_care_pct}% / ${s.kinship_placement_pct}%</strong></div>
    <div class="mini-box accent"><span>FFPSA Claimed</span><strong>${s.ffpsa_prevention_claim_pct}%</strong></div>
    <div class="mini-box emerald"><span>Unclaimed FFPSA Est.</span><strong>${fmtMoney(s.unclaimed_ffpsa_est_usd)}</strong></div>
  `;

  renderMap();
  await Promise.all([runSimulation(), populateBraidCounties(code, preferredCounty), runPolicySearch(), loadProvenance(code)]);
}

async function loadProvenance(code) {
  const prov = await fetchJson(`/api/provenance?state_code=${code}`);
  document.getElementById("prov-source-badge").textContent = prov.state_data_source;
  const sourcesHtml = prov.public_datasets
    .map((d) => `<li><strong>${d.name}:</strong> ${d.detail}</li>`)
    .join("");
  document.getElementById("provenance-body").innerHTML = `
    <ul style="margin:0 0 10px 18px;padding:0">${sourcesHtml}</ul>
    <div style="font-weight:600;color:#e6eefb;margin:8px 0 4px">BigQuery GIS Spatial Join (ST_DISTANCE / ST_DWITHIN)</div>
    <pre>${prov.bigquery_gis_sql.replace(/</g, "&lt;")}</pre>
    <div style="font-weight:600;color:#e6eefb;margin:8px 0 4px">BigQuery Vector Search (ML.GENERATE_EMBEDDING + VECTOR_SEARCH)</div>
    <pre>${prov.bigquery_vector_search_sql.replace(/</g, "&lt;")}</pre>
  `;
}

function downloadMarkdownFile(filename, text) {
  const blob = new Blob([text], { type: "text/markdown;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

function printMarkdownAsPdf(title, mdText) {
  const win = window.open("", "_blank", "width=880,height=740");
  if (!win) return;
  win.document.write(
    `<!DOCTYPE html><html><head><title>${title}</title>` +
    `<style>body{font-family:-apple-system,Inter,sans-serif;max-width:780px;margin:28px auto;color:#111;line-height:1.5;padding:0 18px}h1,h2,h3{color:#0f172a}table{width:100%;border-collapse:collapse;margin:12px 0;font-size:13px}th,td{border:1px solid #cbd5e1;padding:6px 8px;text-align:left}code{background:#f1f5f9;padding:1px 4px;border-radius:4px}</style>` +
    `</head><body>${renderMarkdown(mdText)}</body></html>`
  );
  win.document.close();
  win.focus();
  win.print();
}

async function exportMemo(asPdf = false) {
  const res = await fetchJson("/api/export/memo", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      state_code: state.activeState,
      shift_congregate_pct: Number(document.getElementById("shift-slider").value),
      target_focus: document.getElementById("focus-select").value,
    }),
  });
  if (asPdf) printMarkdownAsPdf(res.filename, res.markdown);
  else downloadMarkdownFile(res.filename, res.markdown);
}

async function exportPacket(asPdf = false) {
  const agesRaw = document.getElementById("braid-ages").value;
  const ages = agesRaw.split(",").map((x) => parseInt(x.trim(), 10)).filter((n) => !Number.isNaN(n));
  const res = await fetchJson("/api/export/packet", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      persona: state.activePersona,
      state_code: document.getElementById("braid-state").value || state.activeState,
      county_name: document.getElementById("braid-county").value || "Statewide",
      child_ages: ages.length ? ages : [state.activePersona === "aging_out_youth" ? 18 : 8],
      attending_college_or_training: document.getElementById("braid-college").checked,
      housing_risk: document.getElementById("braid-housing").checked,
    }),
  });
  if (asPdf) printMarkdownAsPdf(res.filename, res.markdown);
  else downloadMarkdownFile(res.filename, res.markdown);
}

async function runSimulation() {
  const shiftPct = Number(document.getElementById("shift-slider").value);
  const focus = document.getElementById("focus-select").value;
  document.getElementById("shift-val").textContent = `${shiftPct}%`;

  const sim = await fetchJson("/api/simulate", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      state_code: state.activeState,
      shift_congregate_pct: shiftPct,
      target_focus: focus,
    }),
  });
  const imp = sim.projected_impact;
  document.getElementById("roi-results").innerHTML = `
    <div class="mini-box emerald"><span>NEW 50% Fed FFPSA Match</span><strong>${fmtMoney(imp.new_federal_title_ive_ffpsa_match_usd)}</strong></div>
    <div class="mini-box emerald"><span>Net Reinvestable Savings</span><strong>${fmtMoney(imp.net_annual_savings_reinvestable_usd)}</strong></div>
    <div class="mini-box accent"><span>Kids Diverted / 3x Families</span><strong>${fmtInt(imp.children_diverted_from_congregate_care)} / ${fmtInt(imp.at_risk_families_served_upstream)}</strong></div>
    <div class="mini-box"><span>State Fiscal ROI</span><strong>${imp.state_roi_multiple}x</strong></div>
  `;

  document.getElementById("sim-interventions").innerHTML = sim.recommended_clearinghouse_interventions
    .map(
      (p) => `
      <div class="policy-card">
        <strong>${p.title}</strong>
        <div class="meta">${p.rating} &middot; ${p.federal_match_pct}% Federal Match &middot; ~${fmtMoney(p.est_annual_cost_per_child_usd)}/child/yr</div>
        <div class="cite">${p.citation}</div>
      </div>`
    )
    .join("");
}

async function runPolicySearch() {
  const q = document.getElementById("policy-query").value.trim() || "FFPSA prevention kinship";
  const res = await fetchJson(`/api/clearinghouse?q=${encodeURIComponent(q)}&state_code=${state.activeState}&top_k=4`);
  document.getElementById("policy-results").innerHTML = res.results
    .map(
      (d) => `
      <div class="policy-card">
        <strong>${d.title}</strong>
        <div class="meta">${d.clearinghouse_rating} &middot; ${d.federal_match_pct}% Fed Match &middot; ${d.assistance_listing || "Federal/State"}</div>
        <div>${d.summary}</div>
        <div class="cite">${d.citation}</div>
      </div>`
    )
    .join("");
}

async function populateBraidCounties(stateCode, preferredCounty = null) {
  const data = await fetchJson(`/api/counties?state_code=${stateCode}&limit=20`);
  const sel = document.getElementById("braid-county");
  if (data.counties.length) {
    sel.innerHTML = data.counties
      .map((c) => `<option value="${c.county_name}">${c.county_name} (SVI ${c.cdc_svi_score})</option>`)
      .join("");
    if (preferredCounty) sel.value = preferredCounty;
  } else {
    sel.innerHTML = `<option value="Statewide">Statewide (${stateCode})</option>`;
  }
  await runBraiding();
}

async function runBraiding() {
  const stateCode = document.getElementById("braid-state").value || state.activeState;
  const county = document.getElementById("braid-county").value || "Statewide";
  const agesRaw = document.getElementById("braid-ages").value;
  const ages = agesRaw
    .split(",")
    .map((x) => parseInt(x.trim(), 10))
    .filter((n) => !Number.isNaN(n) && n >= 0 && n <= 26);

  const pkg = await fetchJson("/api/braid", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      persona: state.activePersona,
      state_code: stateCode,
      county_name: county,
      child_ages: ages.length ? ages : [state.activePersona === "aging_out_youth" ? 18 : 8],
      attending_college_or_training: document.getElementById("braid-college").checked,
      housing_risk: document.getElementById("braid-housing").checked,
    }),
  });

  const streamsHtml = pkg.braided_funding_streams
    .map(
      (s) => `
      <div class="policy-card">
        <div style="display:flex;justify-content:space-between;gap:8px">
          <strong>${s.program}</strong>
          <strong style="color:#10b981;white-space:nowrap">${fmtMoney(s.estimated_annual_value_usd)}/yr</strong>
        </div>
        <div class="meta">${s.assistance_listing} &middot; ${s.funding_level}</div>
        <div>${s.why_eligible}</div>
        <div class="cite">${s.citation}</div>
      </div>`
    )
    .join("");

  const providersHtml = pkg.nearest_gis_providers
    .slice(0, 3)
    .map(
      (p) => `
      <div class="policy-card">
        <strong>${p.name}</strong> <span class="badge">${p.distance_km} km</span>
        <div class="meta">${p.city}, ${p.state_code} &middot; ${p.phone} &middot; ${p.funding_streams}</div>
        <div>${p.services_summary}</div>
      </div>`
    )
    .join("");

  const checklistHtml = pkg.action_checklist
    .map(
      (c) => `<div class="policy-card"><strong>${c.window}:</strong> ${c.action}</div>`
    )
    .join("");

  document.getElementById("braid-output").innerHTML = `
    <div class="braid-hero">
      <div>
        <span class="kpi-label">Already-Funded Annual Support Unlocked (${pkg.county_name}, ${pkg.state_code})</span>
        <strong>${fmtMoney(pkg.total_annual_funding_unlocked_usd)}/yr</strong>
      </div>
      <div>
        <span class="kpi-label">Reactive Crisis Cost Avoided</span>
        <strong style="color:#38bdf8">${fmtMoney(pkg.estimated_crisis_cost_avoided_usd)}/yr</strong>
      </div>
    </div>
    <div class="braid-section-title">1. Braided Federal &amp; State Funding Stack</div>
    ${streamsHtml}
    <div class="braid-section-title">2. Nearest GIS-Matched Support Hubs (ST_DISTANCE)</div>
    ${providersHtml}
    <div class="braid-section-title">3. Action Checklist</div>
    ${checklistHtml}
  `;
}

function switchTab(tabName) {
  document.querySelectorAll(".tab-btn").forEach((b) => b.classList.toggle("active", b.dataset.tab === tabName));
  document.querySelectorAll(".tab-pane").forEach((p) => p.classList.toggle("active", p.id === `tab-${tabName}`));
}

function renderMarkdown(md) {
  const esc = (s) =>
    s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  const inline = (s) =>
    esc(s)
      .replace(/`([^`]+)`/g, "<code>$1</code>")
      .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
      .replace(/\*([^*]+)\*/g, "<em>$1</em>")
      .replace(/_([^_]+)_/g, "<em>$1</em>");

  const lines = (md || "").split("\n");
  let html = "";
  let inList = false;
  let inTable = false;
  let tableHeaderDone = false;
  const closeBlocks = () => {
    if (inList) { html += "</ul>"; inList = false; }
    if (inTable) { html += "</tbody></table></div>"; inTable = false; tableHeaderDone = false; }
  };

  for (const raw of lines) {
    const line = raw.trim();
    if (!line) {
      closeBlocks();
      continue;
    }
    if (/^---+$/.test(line)) {
      closeBlocks();
      html += `<hr style="border:none;border-top:1px solid #243452;margin:8px 0"/>`;
    } else if (line.startsWith("|") && line.endsWith("|")) {
      if (inList) { html += "</ul>"; inList = false; }
      const cells = line.slice(1, -1).split("|").map((c) => c.trim());
      if (cells.every((c) => /^:?-+:?$/.test(c))) continue;
      if (!inTable) {
        html += `<div class="table-wrap"><table style="margin:6px 0"><thead><tr>${cells.map((c) => `<th>${inline(c)}</th>`).join("")}</tr></thead><tbody>`;
        inTable = true;
        tableHeaderDone = true;
      } else {
        html += `<tr>${cells.map((c) => `<td>${inline(c)}</td>`).join("")}</tr>`;
      }
    } else if (line.startsWith("#### ")) {
      closeBlocks();
      html += `<h4>${inline(line.slice(5))}</h4>`;
    } else if (line.startsWith("### ")) {
      closeBlocks();
      html += `<h3>${inline(line.slice(4))}</h3>`;
    } else if (line.startsWith("## ")) {
      closeBlocks();
      html += `<h3 style="font-size:14.5px">${inline(line.slice(3))}</h3>`;
    } else if (line.startsWith("# ")) {
      closeBlocks();
      html += `<h3 style="font-size:15.5px">${inline(line.slice(2))}</h3>`;
    } else if (line.startsWith("- ") || line.startsWith("* ")) {
      if (inTable) { html += "</tbody></table></div>"; inTable = false; tableHeaderDone = false; }
      if (!inList) { html += "<ul>"; inList = true; }
      html += `<li>${inline(line.slice(2))}</li>`;
    } else {
      closeBlocks();
      html += `<p style="margin:4px 0">${inline(line)}</p>`;
    }
  }
  closeBlocks();
  return html;
}

async function sendChat(text) {
  const box = document.getElementById("chat-messages");
  const uDiv = document.createElement("div");
  uDiv.className = "msg msg-user";
  uDiv.innerHTML = `<strong>You</strong><p style="margin:2px 0">${text.replace(/</g, "&lt;")}</p>`;
  box.appendChild(uDiv);

  const loading = document.createElement("div");
  loading.className = "msg msg-bot";
  loading.innerHTML = `<strong>CareLedger ADK v2 Swarm</strong><p style="margin:2px 0">Running BigQuery GIS / FFPSA tools...</p>`;
  box.appendChild(loading);
  box.scrollTop = box.scrollHeight;

  try {
    const res = await fetchJson("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        message: text,
        state_code: state.activeState,
      }),
    });
    document.getElementById("chat-engine-badge").textContent = res.engine || "ADK v2";
    const noteHtml = res.note ? `<p style="margin:8px 0 0;font-size:11px;color:#93a7c6">${res.note.replace(/</g, "&lt;")}</p>` : "";
    loading.innerHTML = `<strong>CareLedger (${res.engine || "ADK v2"})</strong>${renderMarkdown(res.reply || "")}${noteHtml}`;
  } catch (err) {
    loading.innerHTML = `<strong>CareLedger Error</strong><p style="margin:2px 0">${err.message}</p>`;
  }
  box.scrollTop = box.scrollHeight;
}

document.addEventListener("DOMContentLoaded", () => {
  initMap();
  loadHealthAndStates();

  document.querySelectorAll(".preset-btn").forEach((btn) =>
    btn.addEventListener("click", () => applyPreset(btn.dataset.preset))
  );
  document.querySelectorAll(".tab-btn").forEach((btn) =>
    btn.addEventListener("click", () => switchTab(btn.dataset.tab))
  );
  document.getElementById("state-select").addEventListener("change", (e) => selectState(e.target.value));
  document.getElementById("shift-slider").addEventListener("input", runSimulation);
  document.getElementById("focus-select").addEventListener("change", runSimulation);
  document.getElementById("policy-search-btn").addEventListener("click", runPolicySearch);
  document.getElementById("policy-query").addEventListener("keydown", (e) => {
    if (e.key === "Enter") runPolicySearch();
  });

  document.querySelectorAll(".persona-btn").forEach((btn) =>
    btn.addEventListener("click", () => {
      state.activePersona = btn.dataset.persona;
      document.querySelectorAll(".persona-btn").forEach((b) => b.classList.toggle("active", b === btn));
      document.getElementById("braid-ages").value = state.activePersona === "aging_out_youth" ? "18" : "7, 11";
      runBraiding();
    })
  );
  document.getElementById("braid-state").addEventListener("change", (e) => populateBraidCounties(e.target.value));
  document.getElementById("braid-county").addEventListener("change", runBraiding);
  document.getElementById("braid-run-btn").addEventListener("click", runBraiding);
  document.getElementById("export-memo-md-btn").addEventListener("click", () => exportMemo(false));
  document.getElementById("export-memo-print-btn").addEventListener("click", () => exportMemo(true));
  document.getElementById("export-packet-md-btn").addEventListener("click", () => exportPacket(false));
  document.getElementById("export-packet-print-btn").addEventListener("click", () => exportPacket(true));

  document.querySelectorAll(".chip").forEach((chip) =>
    chip.addEventListener("click", () => sendChat(chip.dataset.prompt))
  );
  document.getElementById("chat-form").addEventListener("submit", (e) => {
    e.preventDefault();
    const inp = document.getElementById("chat-input");
    const val = inp.value.trim();
    if (!val) return;
    inp.value = "";
    sendChat(val);
  });
});
