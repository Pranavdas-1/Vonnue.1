/**
 * app.js — Speaker Decision Companion System
 * Dynamic forms, API communication, result rendering.
 * No frameworks; vanilla JS only.
 */

"use strict";

// ─────────────────────────────────────────────────────────────
// Global state
// ─────────────────────────────────────────────────────────────

let speakerCount = 0;
let criteriaRegistry = [];
let penaltyDefaults = {};
let ahpComputedWeights = null;

const DEFAULT_WEIGHTS = {
  brand_priority: 0.05, sound_clarity: 0.12, distortion_max_vol: 0.08,
  aesthetics: 0.04, size_score: 0.03, orientation_support: 0.03,
  heaviness: 0.04, battery_backup_hours: 0.10, multi_pairing: 0.04,
  bass_quality: 0.08, accessories_count: 0.03, ip_rating: 0.06,
  charging_type_score: 0.05, charging_wattage: 0.04, num_drivers: 0.04,
  durability: 0.07, bluetooth_version: 0.05, app_support: 0.05,
};

const CRITERIA_LABELS = {
  brand_priority: "Brand Priority (1–5)",
  sound_clarity: "Sound Clarity (1–10)",
  distortion_max_vol: "Distortion at Max Vol (1–10) ↓",
  aesthetics: "Aesthetics (1–10)",
  size_score: "Size Score (1–10)",
  orientation_support: "Orientation Support (0=portrait,1=landscape,2=both)",
  heaviness: "Heaviness (grams) ↓",
  battery_backup_hours: "Battery Backup (hours)",
  multi_pairing: "Multi-pairing (0=No, 1=Yes)",
  bass_quality: "Bass Quality (1–10)",
  accessories_count: "Accessories Count",
  ip_rating: "IP Rating (numeric suffix, e.g. 7 for IPX7)",
  charging_type_score: "Charging Type (0=µUSB 1=Prop 2=USB-A 3=USB-C)",
  charging_wattage: "Charging Wattage (W)",
  num_drivers: "Number of Drivers",
  durability: "Durability (1–10)",
  bluetooth_version: "Bluetooth Version (e.g. 5.3)",
  app_support: "App Support (0=No, 1=Yes)",
};

const STEP_MAP = {
  brand_priority: 1, sound_clarity: 0.5, distortion_max_vol: 0.5,
  aesthetics: 0.5, size_score: 0.5, orientation_support: 1,
  heaviness: 10, battery_backup_hours: 1, multi_pairing: 1,
  bass_quality: 0.5, accessories_count: 1, ip_rating: 1,
  charging_type_score: 1, charging_wattage: 1, num_drivers: 1,
  durability: 0.5, bluetooth_version: 0.1, app_support: 1,
};

const MIN_MAP = {
  brand_priority: 1, sound_clarity: 1, distortion_max_vol: 1, aesthetics: 1,
  size_score: 1, orientation_support: 0, heaviness: 0, battery_backup_hours: 0,
  multi_pairing: 0, bass_quality: 1, accessories_count: 0, ip_rating: 0,
  charging_type_score: 0, charging_wattage: 0, num_drivers: 1, durability: 1,
  bluetooth_version: 1, app_support: 0,
};

// ─────────────────────────────────────────────────────────────
// Init
// ─────────────────────────────────────────────────────────────

document.addEventListener("DOMContentLoaded", async () => {
  await Promise.all([fetchCriteria(), fetchPenalties()]);
  buildWeightControls();
  buildPenaltyControls();
  buildCriteriaTable();
  buildAhpCriteriaCheckboxes();
  addSpeaker();
  addSpeaker();
});

async function fetchCriteria() {
  try {
    const r = await fetch("/api/criteria");
    const data = await r.json();
    criteriaRegistry = data.criteria;
  } catch { criteriaRegistry = []; }
}

async function fetchPenalties() {
  try {
    const r = await fetch("/api/penalties");
    const data = await r.json();
    penaltyDefaults = data;
  } catch { penaltyDefaults = {}; }
}

// ─────────────────────────────────────────────────────────────
// Navigation
// ─────────────────────────────────────────────────────────────

function showSection(name, el) {
  document.querySelectorAll(".section").forEach(s => s.classList.remove("visible"));
  document.querySelectorAll(".nav-link").forEach(l => l.classList.remove("active"));
  const sec = document.getElementById("sec-" + name);
  if (sec) sec.classList.add("visible");
  if (el) el.classList.add("active");
}

// ─────────────────────────────────────────────────────────────
// Speakers
// ─────────────────────────────────────────────────────────────

function addSpeaker() {
  speakerCount++;
  const idx = speakerCount;
  const container = document.getElementById("speakers-container");
  const block = document.createElement("div");
  block.className = "speaker-block";
  block.id = `speaker-block-${idx}`;

  const criteriaInputs = Object.entries(CRITERIA_LABELS).map(([key, label]) => {
    const step = STEP_MAP[key] ?? 1;
    const min  = MIN_MAP[key] ?? 0;
    return `
      <div>
        <label for="sp${idx}_${key}">${label}</label>
        <input type="number" id="sp${idx}_${key}" name="${key}" step="${step}" min="${min}" placeholder="0" required>
      </div>`;
  }).join("");

  block.innerHTML = `
    <h4>Speaker #${idx}</h4>
    <button class="btn btn-danger btn-sm remove-btn" onclick="removeSpeaker(${idx})">✕ Remove</button>
    <div class="form-row" style="margin-bottom:12px">
      <div>
        <label for="sp${idx}_name">Speaker Name *</label>
        <input type="text" id="sp${idx}_name" placeholder="e.g. JBL Charge 5" required>
      </div>
      <div>
        <label for="sp${idx}_brand">Brand *</label>
        <input type="text" id="sp${idx}_brand" placeholder="e.g. JBL" required>
      </div>
    </div>
    <div class="form-grid">${criteriaInputs}</div>
    <div style="margin-top:14px;border-top:1px solid var(--border);padding-top:12px">
      <div style="display:flex;gap:20px;flex-wrap:wrap">
        <label style="display:flex;align-items:center;gap:8px;color:var(--text);font-size:13px;cursor:pointer">
          <input type="checkbox" id="sp${idx}_battery_flag" style="accent-color:var(--warn);width:16px;height:16px">
          Battery tested at 50–60% volume only
        </label>
        <label style="display:flex;align-items:center;gap:8px;color:var(--text);font-size:13px;cursor:pointer">
          <input type="checkbox" id="sp${idx}_clarity_flag" style="accent-color:var(--danger);width:16px;height:16px">
          Known clarity degradation after 6–8 months
        </label>
      </div>
    </div>`;

  container.appendChild(block);
  container.querySelector(`#sp${idx}_name`).focus();
}

function removeSpeaker(idx) {
  const block = document.getElementById(`speaker-block-${idx}`);
  if (block) block.remove();
}

function clearAllSpeakers() {
  document.getElementById("speakers-container").innerHTML = "";
  speakerCount = 0;
}

function readSpeakers() {
  const blocks = document.querySelectorAll(".speaker-block");
  const speakers = [];
  for (const block of blocks) {
    const id = block.id.split("-")[2];
    const name  = block.querySelector(`#sp${id}_name`)?.value?.trim();
    const brand = block.querySelector(`#sp${id}_brand`)?.value?.trim();
    if (!name || !brand) throw new Error(`Speaker #${id} is missing name or brand.`);

    const criteriaVals = {};
    for (const key of Object.keys(CRITERIA_LABELS)) {
      const inp = block.querySelector(`#sp${id}_${key}`);
      if (!inp || inp.value === "") throw new Error(`Speaker "${name}" is missing value for: ${CRITERIA_LABELS[key]}`);
      criteriaVals[key] = parseFloat(inp.value);
    }

    const battery_at_low_volume = !!block.querySelector(`#sp${id}_battery_flag`)?.checked;
    const known_clarity_drop    = !!block.querySelector(`#sp${id}_clarity_flag`)?.checked;

    speakers.push({ name, brand, ...criteriaVals, flags: { battery_at_low_volume, known_clarity_drop } });
  }
  return speakers;
}

function loadSampleData() {
  clearAllSpeakers();

  const samples = [
    {
      name: "JBL Charge 5", brand: "JBL",
      brand_priority:4, sound_clarity:8, distortion_max_vol:3, aesthetics:8, size_score:6,
      orientation_support:2, heaviness:960, battery_backup_hours:20, multi_pairing:1,
      bass_quality:8, accessories_count:2, ip_rating:7, charging_type_score:3,
      charging_wattage:15, num_drivers:2, durability:8, bluetooth_version:5.1, app_support:1,
      flags:{ battery_at_low_volume:false, known_clarity_drop:false }
    },
    {
      name: "Sony SRS-XB33", brand: "Sony",
      brand_priority:5, sound_clarity:7.5, distortion_max_vol:4, aesthetics:7, size_score:6,
      orientation_support:1, heaviness:800, battery_backup_hours:24, multi_pairing:1,
      bass_quality:9, accessories_count:1, ip_rating:7, charging_type_score:3,
      charging_wattage:15, num_drivers:3, durability:7, bluetooth_version:5.0, app_support:1,
      flags:{ battery_at_low_volume:true, known_clarity_drop:false }
    },
    {
      name: "Bose SoundLink Flex", brand: "Bose",
      brand_priority:5, sound_clarity:9, distortion_max_vol:2, aesthetics:9, size_score:5,
      orientation_support:2, heaviness:590, battery_backup_hours:12, multi_pairing:0,
      bass_quality:7, accessories_count:1, ip_rating:7, charging_type_score:3,
      charging_wattage:15, num_drivers:2, durability:9, bluetooth_version:5.3, app_support:1,
      flags:{ battery_at_low_volume:false, known_clarity_drop:false }
    },
    {
      name: "Tribit StormBox Micro 2", brand: "Tribit",
      brand_priority:2, sound_clarity:6.5, distortion_max_vol:5, aesthetics:6, size_score:3,
      orientation_support:0, heaviness:220, battery_backup_hours:12, multi_pairing:0,
      bass_quality:6, accessories_count:1, ip_rating:7, charging_type_score:3,
      charging_wattage:10, num_drivers:2, durability:6, bluetooth_version:5.3, app_support:0,
      flags:{ battery_at_low_volume:true, known_clarity_drop:false }
    },
    {
      name: "Anker Soundcore Motion Boom", brand: "Anker",
      brand_priority:3, sound_clarity:7, distortion_max_vol:4, aesthetics:6, size_score:8,
      orientation_support:1, heaviness:1650, battery_backup_hours:24, multi_pairing:1,
      bass_quality:9, accessories_count:2, ip_rating:6, charging_type_score:3,
      charging_wattage:20, num_drivers:4, durability:7, bluetooth_version:5.0, app_support:1,
      flags:{ battery_at_low_volume:false, known_clarity_drop:false }
    },
  ];

  samples.forEach((sp, i) => {
    addSpeaker();
    const id = speakerCount;
    setVal(`sp${id}_name`, sp.name);
    setVal(`sp${id}_brand`, sp.brand);
    for (const key of Object.keys(CRITERIA_LABELS)) setVal(`sp${id}_${key}`, sp[key]);
    if (sp.flags?.battery_at_low_volume)  checkBox(`sp${id}_battery_flag`);
    if (sp.flags?.known_clarity_drop)    checkBox(`sp${id}_clarity_flag`);
  });
}

function setVal(id, val) {
  const el = document.getElementById(id);
  if (el) el.value = val;
}
function checkBox(id) {
  const el = document.getElementById(id);
  if (el) el.checked = true;
}

// ─────────────────────────────────────────────────────────────
// Weights
// ─────────────────────────────────────────────────────────────

function buildWeightControls() {
  const container = document.getElementById("weight-controls");
  container.innerHTML = "";
  for (const [key, label] of Object.entries(CRITERIA_LABELS)) {
    const val = DEFAULT_WEIGHTS[key] ?? 0.05;
    const shortLabel = label.split("(")[0].trim();
    const row = document.createElement("div");
    row.className = "weight-row";
    row.innerHTML = `
      <label for="w_${key}" title="${label}">${shortLabel}</label>
      <input type="range" id="w_${key}" min="0" max="1" step="0.01" value="${val}"
             oninput="updateWeightVal('${key}', this.value)">
      <span class="weight-val" id="wv_${key}">${pct(val)}</span>`;
    container.appendChild(row);
  }
}

function updateWeightVal(key, val) {
  const el = document.getElementById(`wv_${key}`);
  if (el) el.textContent = pct(parseFloat(val));
}

function getWeights() {
  const w = {};
  for (const key of Object.keys(CRITERIA_LABELS)) {
    const el = document.getElementById(`w_${key}`);
    w[key] = el ? parseFloat(el.value) : DEFAULT_WEIGHTS[key];
  }
  return w;
}

function equaliseWeights() {
  const keys = Object.keys(CRITERIA_LABELS);
  const eq = (1 / keys.length).toFixed(3);
  keys.forEach(key => { setVal(`w_${key}`, eq); updateWeightVal(key, eq); });
}

function resetWeights() {
  for (const [key, val] of Object.entries(DEFAULT_WEIGHTS)) {
    setVal(`w_${key}`, val); updateWeightVal(key, val);
  }
}

function pct(v) { return (parseFloat(v) * 100).toFixed(0) + "%"; }

// ─────────────────────────────────────────────────────────────
// Penalties
// ─────────────────────────────────────────────────────────────

const PENALTY_META = {
  battery_volume_claim: "Battery tested at 50–60% volume only",
  clarity_degradation:  "Known clarity drop after 6–8 months",
  old_bluetooth:        "Bluetooth version < 5.0",
  micro_usb:            "Micro-USB charging connector",
  no_usb_c:             "Not using USB-C (excludes micro-USB)",
};

function buildPenaltyControls() {
  const container = document.getElementById("penalty-controls");
  container.innerHTML = "";
  const maxPen = (penaltyDefaults.max_total_penalty || 0.5);
  document.getElementById("max-penalty-val").textContent = pct(maxPen);

  const penRules = penaltyDefaults.penalties || [
    { id: "battery_volume_claim", default_deduction: 0.15 },
    { id: "clarity_degradation",  default_deduction: 0.12 },
    { id: "old_bluetooth",        default_deduction: 0.10 },
    { id: "micro_usb",            default_deduction: 0.08 },
    { id: "no_usb_c",             default_deduction: 0.05 },
  ];

  for (const rule of penRules) {
    const desc = PENALTY_META[rule.id] || rule.id;
    const row = document.createElement("div");
    row.style.cssText = "display:flex;align-items:center;gap:12px;margin-bottom:12px;padding-bottom:12px;border-bottom:1px solid var(--border)";
    row.innerHTML = `
      <label style="display:flex;align-items:center;gap:8px;flex:1;margin:0;cursor:pointer">
        <input type="checkbox" id="pen_en_${rule.id}" checked style="accent-color:var(--danger);width:14px;height:14px">
        <span>${desc}</span>
      </label>
      <div style="display:flex;align-items:center;gap:6px">
        <span class="muted">Deduction:</span>
        <input type="number" id="pen_val_${rule.id}" value="${rule.default_deduction}" min="0" max="1" step="0.01"
               style="width:80px">
      </div>`;
    container.appendChild(row);
  }

  const maxRow = document.createElement("div");
  maxRow.innerHTML = `
    <div style="display:flex;align-items:center;gap:12px;margin-top:8px">
      <label style="margin:0;flex:1">Max total penalty per speaker:</label>
      <input type="number" id="pen_max" value="${maxPen}" min="0" max="1" step="0.05" style="width:80px">
    </div>`;
  container.appendChild(maxRow);
}

function getPenaltyConfig() {
  return {
    battery_volume_claim:        parseFloat(document.getElementById("pen_val_battery_volume_claim")?.value ?? 0.15),
    clarity_degradation:         parseFloat(document.getElementById("pen_val_clarity_degradation")?.value  ?? 0.12),
    old_bluetooth:               parseFloat(document.getElementById("pen_val_old_bluetooth")?.value        ?? 0.10),
    micro_usb:                   parseFloat(document.getElementById("pen_val_micro_usb")?.value            ?? 0.08),
    no_usb_c:                    parseFloat(document.getElementById("pen_val_no_usb_c")?.value             ?? 0.05),
    max_total_penalty:           parseFloat(document.getElementById("pen_max")?.value                      ?? 0.50),
    enable_battery_volume_claim: document.getElementById("pen_en_battery_volume_claim")?.checked ?? true,
    enable_clarity_degradation:  document.getElementById("pen_en_clarity_degradation")?.checked  ?? true,
    enable_old_bluetooth:        document.getElementById("pen_en_old_bluetooth")?.checked         ?? true,
    enable_micro_usb:            document.getElementById("pen_en_micro_usb")?.checked             ?? true,
    enable_no_usb_c:             document.getElementById("pen_en_no_usb_c")?.checked              ?? true,
  };
}

// ─────────────────────────────────────────────────────────────
// Ranking
// ─────────────────────────────────────────────────────────────

async function runRanking() {
  const alertBox = document.getElementById("rank-alert");
  const resultsBox = document.getElementById("rank-results");
  const spinner = document.getElementById("rank-spinner");
  const btn = document.getElementById("rank-btn");

  alertBox.innerHTML = "";
  resultsBox.innerHTML = "";

  let speakers, weights, penalty_config;
  try {
    speakers       = readSpeakers();
    weights        = getWeights();
    penalty_config = getPenaltyConfig();
  } catch (err) {
    alertBox.innerHTML = alert("error", "⚠ " + err.message);
    return;
  }

  if (speakers.length < 2) {
    alertBox.innerHTML = alert("warn", "Please add at least 2 speakers to compare.");
    return;
  }

  btn.classList.add("hidden");
  spinner.classList.remove("hidden");

  try {
    const res = await fetch("/api/rank", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ speakers, weights, penalty_config }),
    });

    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || res.statusText);
    }

    const data = await res.json();
    resultsBox.innerHTML = renderRankResults(data);
  } catch (err) {
    alertBox.innerHTML = alert("error", "Error: " + err.message);
  } finally {
    btn.classList.remove("hidden");
    spinner.classList.add("hidden");
  }
}

function renderRankResults(data) {
  let html = `<div class="alert alert-info">
    Ranked <strong>${data.total_speakers_evaluated}</strong> speakers using <em>${data.method}</em>.
  </div>`;

  for (const r of data.rankings) {
    const rankClass = r.rank <= 3 ? `rank-${r.rank}` : "rank-n";
    const scoreMax = 1.0;
    const scoreWidth = Math.min(100, (r.final_score / scoreMax) * 100).toFixed(1);

    // Breakdown bars (top 9)
    const sortedBreakdown = Object.entries(r.weighted_breakdown)
      .sort(([,a],[,b]) => b - a).slice(0, 9);
    const maxBarVal = sortedBreakdown[0]?.[1] || 1;

    const bars = sortedBreakdown.map(([key, val]) => {
      const label = CRITERIA_LABELS[key]?.split("(")[0]?.trim() || key;
      const barW  = ((val / maxBarVal) * 100).toFixed(1);
      return `<div class="bar-row">
        <div class="bar-label"><span>${label}</span><span>${val.toFixed(4)}</span></div>
        <div class="bar-track"><div class="bar-fill" style="width:${barW}%"></div></div>
      </div>`;
    }).join("");

    // Penalties
    let penHtml = "";
    if (r.penalty_breakdown.length > 0) {
      penHtml = `<ul class="penalties-list">
        ${r.penalty_breakdown.map(p => `<li>⚠ ${p.description} (−${(p.deduction*100).toFixed(0)}%)</li>`).join("")}
      </ul>`;
    } else {
      penHtml = `<p class="muted" style="font-size:12px;margin-bottom:10px">✓ No penalties applied.</p>`;
    }

    // Top contributors tags
    const contribTags = r.top_contributors
      .map(c => `<span class="contributor-tag">${c}</span>`).join("");

    html += `
    <div class="result-card">
      <div class="result-header">
        <div class="rank-badge ${rankClass}">${r.rank}</div>
        <div>
          <h3>${escHtml(r.speaker_name)}</h3>
          <div class="brand">${escHtml(r.brand)}</div>
        </div>
        <div class="score-pill">${r.final_score.toFixed(4)}</div>
      </div>

      <div class="scores-row">
        <span class="raw-text">Weighted: ${r.raw_weighted_score.toFixed(4)}</span>
        ${r.total_penalty > 0 ? `<span class="penalty-text">Penalty: −${r.total_penalty.toFixed(4)}</span>` : ""}
        <span>Final: <strong>${r.final_score.toFixed(4)}</strong></span>
      </div>

      <div style="margin-bottom:10px">
        <div class="bar-row">
          <div class="bar-label"><span>Final Score</span><span>${(r.final_score*100).toFixed(1)}%</span></div>
          <div class="bar-track"><div class="bar-fill" style="width:${scoreWidth}%;background:linear-gradient(90deg,var(--good),var(--accent))"></div></div>
        </div>
      </div>

      <p class="muted" style="font-size:11px;margin-bottom:8px">TOP CONTRIBUTING CRITERIA</p>
      <div class="top-contributors">${contribTags}</div>

      <p class="muted" style="font-size:11px;margin-bottom:8px">WEIGHTED BREAKDOWN (TOP 9)</p>
      <div class="breakdown-grid">${bars}</div>

      <p class="muted" style="font-size:11px;margin-bottom:8px">PENALTIES</p>
      ${penHtml}

      <p class="muted" style="font-size:11px;margin-bottom:6px">EXPLANATION</p>
      <div class="explanation-box">${escHtml(r.explanation)}</div>
    </div>`;
  }
  return html;
}

// ─────────────────────────────────────────────────────────────
// AHP
// ─────────────────────────────────────────────────────────────

function buildAhpCriteriaCheckboxes() {
  const container = document.getElementById("ahp-criteria-select");
  container.innerHTML = "";
  for (const [key, label] of Object.entries(CRITERIA_LABELS)) {
    const shortLabel = label.split("(")[0].trim();
    const div = document.createElement("div");
    div.innerHTML = `
      <label style="display:flex;align-items:center;gap:8px;cursor:pointer;font-size:12px;color:var(--text)">
        <input type="checkbox" class="ahp-crit-cb" value="${key}"
               style="accent-color:var(--accent);width:14px;height:14px">
        ${shortLabel}
      </label>`;
    container.appendChild(div);
  }
}

function getSelectedAhpCriteria() {
  return Array.from(document.querySelectorAll(".ahp-crit-cb:checked")).map(cb => cb.value);
}

function buildAhpMatrix() {
  const criteria = getSelectedAhpCriteria();
  if (criteria.length < 2) {
    alert("warn", "Select at least 2 criteria."); return;
  }
  const card = document.getElementById("ahp-matrix-card");
  const table = document.getElementById("ahp-matrix-table");
  card.classList.remove("hidden");

  const n = criteria.length;
  let head = "<thead><tr><th></th>";
  let body = "<tbody>";

  const shortLabels = criteria.map(k => CRITERIA_LABELS[k]?.split("(")[0]?.trim() || k);
  for (const lbl of shortLabels) head += `<th title="${lbl}">${lbl.length > 14 ? lbl.slice(0, 13) + "…" : lbl}</th>`;
  head += "</tr></thead>";

  for (let i = 0; i < n; i++) {
    body += `<tr><th>${shortLabels[i].length > 14 ? shortLabels[i].slice(0, 13) + "…" : shortLabels[i]}</th>`;
    for (let j = 0; j < n; j++) {
      if (i === j) {
        body += `<td><input type="number" value="1" readonly style="background:var(--surface2);color:var(--muted);cursor:not-allowed" data-i="${i}" data-j="${j}"></td>`;
      } else if (i < j) {
        body += `<td><input type="number" id="ahp_${i}_${j}" value="1" min="0.111" max="9" step="0.5"
                            oninput="mirrorAhp(${i},${j},this.value)" data-i="${i}" data-j="${j}"></td>`;
      } else {
        body += `<td><input type="number" id="ahp_${i}_${j}" value="1" readonly style="background:var(--surface2);color:var(--muted)" data-i="${i}" data-j="${j}"></td>`;
      }
    }
    body += "</tr>";
  }
  body += "</tbody>";
  table.innerHTML = head + body;
}

function mirrorAhp(i, j, val) {
  const el = document.getElementById(`ahp_${j}_${i}`);
  if (el) { el.value = (1 / parseFloat(val)).toFixed(4); }
}

function readAhpMatrix() {
  const criteria = getSelectedAhpCriteria();
  const n = criteria.length;
  const matrix = [];
  for (let i = 0; i < n; i++) {
    const row = [];
    for (let j = 0; j < n; j++) {
      const el = document.getElementById(`ahp_${i}_${j}`);
      row.push(el ? parseFloat(el.value) : (i === j ? 1 : 1));
    }
    matrix.push(row);
  }
  return { criteria, matrix };
}

async function computeAhpWeights() {
  const { criteria, matrix } = readAhpMatrix();
  const resultDiv = document.getElementById("ahp-result");
  resultDiv.innerHTML = "";

  try {
    const res = await fetch("/api/ahp/weights", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ criteria, matrix }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || res.statusText);

    ahpComputedWeights = data.weights;

    const crClass = data.is_consistent ? "cr-ok" : "cr-bad";
    const crIcon  = data.is_consistent ? "✓" : "✗";

    let weightRows = "";
    const sorted = Object.entries(data.weights)
      .filter(([,v]) => v > 0)
      .sort(([,a],[,b]) => b - a);
    for (const [key, val] of sorted) {
      const lbl = CRITERIA_LABELS[key]?.split("(")[0]?.trim() || key;
      weightRows += `<div class="ahp-stat"><span>${lbl}</span><span class="stat-val">${(val*100).toFixed(2)}%</span></div>`;
    }

    resultDiv.innerHTML = `
      <div class="ahp-result mt-16">
        <div class="ahp-stat"><span>λ_max</span><span class="stat-val">${data.lambda_max.toFixed(4)}</span></div>
        <div class="ahp-stat"><span>Consistency Index (CI)</span><span class="stat-val">${data.consistency_index.toFixed(4)}</span></div>
        <div class="ahp-stat"><span>Consistency Ratio (CR)</span><span class="stat-val ${crClass}">${crIcon} ${data.consistency_ratio.toFixed(4)}</span></div>
        ${data.warning ? `<div class="alert alert-warn mt-8">${data.warning}</div>` : ""}
        <div style="margin-top:12px;border-top:1px solid var(--border);padding-top:12px">
          <p class="muted" style="font-size:11px;margin-bottom:8px">DERIVED WEIGHTS</p>
          ${weightRows}
        </div>
      </div>`;
  } catch (err) {
    resultDiv.innerHTML = alert("error", "AHP error: " + err.message);
  }
}

function applyAhpWeights() {
  if (!ahpComputedWeights) {
    alert("Please compute AHP weights first."); return;
  }
  for (const [key, val] of Object.entries(ahpComputedWeights)) {
    const el = document.getElementById(`w_${key}`);
    if (el) { el.value = val; updateWeightVal(key, val); }
  }
  showSection("weights", document.querySelector('[data-section="weights"]'));
  document.querySelector('[data-section="weights"]')?.classList.add("active");
  document.querySelector('[data-section="ahp"]')?.classList.remove("active");
}

// ─────────────────────────────────────────────────────────────
// Criteria table
// ─────────────────────────────────────────────────────────────

function buildCriteriaTable() {
  const wrap = document.getElementById("criteria-table-wrap");
  const data = criteriaRegistry.length > 0 ? criteriaRegistry : builtInCriteriaFallback();
  let html = `<table style="width:100%;border-collapse:collapse;font-size:12px">
    <thead>
      <tr style="text-align:left;color:var(--muted)">
        <th style="padding:8px;border-bottom:1px solid var(--border)">#</th>
        <th style="padding:8px;border-bottom:1px solid var(--border)">Key</th>
        <th style="padding:8px;border-bottom:1px solid var(--border)">Label</th>
        <th style="padding:8px;border-bottom:1px solid var(--border)">Type</th>
        <th style="padding:8px;border-bottom:1px solid var(--border)">Range</th>
        <th style="padding:8px;border-bottom:1px solid var(--border)">Description</th>
      </tr>
    </thead><tbody>`;

  data.forEach((c, i) => {
    const typeColor = c.criterion_type === "benefit" ? "var(--good)" : "var(--danger)";
    html += `<tr style="border-bottom:1px solid var(--border)">
      <td style="padding:8px;color:var(--muted)">${i+1}</td>
      <td style="padding:8px;font-family:var(--mono);font-size:11px">${c.key}</td>
      <td style="padding:8px;font-weight:500">${c.label}</td>
      <td style="padding:8px;color:${typeColor};text-transform:capitalize">${c.criterion_type}</td>
      <td style="padding:8px;color:var(--muted)">${c.value_range}</td>
      <td style="padding:8px;color:var(--muted)">${c.description}</td>
    </tr>`;
  });
  html += "</tbody></table>";
  wrap.innerHTML = html;
}

function builtInCriteriaFallback() {
  return Object.entries(CRITERIA_LABELS).map(([key, label]) => ({
    key, label: label.split("(")[0].trim(),
    criterion_type: ["distortion_max_vol","heaviness"].includes(key) ? "cost" : "benefit",
    value_range: label.match(/\(([^)]+)\)/)?.[1] || "—",
    description: "—",
  }));
}

// ─────────────────────────────────────────────────────────────
// Helpers
// ─────────────────────────────────────────────────────────────

function alert(type, msg) {
  return `<div class="alert alert-${type}">${msg}</div>`;
}

function escHtml(str) {
  return String(str)
    .replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;")
    .replace(/"/g,"&quot;").replace(/'/g,"&#39;");
}
