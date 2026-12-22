(function () {
  "use strict";

  const boot = JSON.parse(document.getElementById("bootstrap").textContent);

  const FIELDS = {
    vdd:  { label: "V_DD", unit: "V",    step: 0.5 },
    rd:   { label: "R_D",  unit: "kΩ",   step: 0.1 },
    rs:   { label: "R_S",  unit: "kΩ",   step: 0.1 },
    r1:   { label: "R_1",  unit: "kΩ",   step: 10 },
    r2:   { label: "R_2",  unit: "kΩ",   step: 10 },
    vg:   { label: "V_G (gate supply)", unit: "V", step: 0.5 },
    idss: { label: "I_DSS", unit: "mA",  step: 0.5 },
    vp:   { label: "V_P = V_GS(off)", unit: "V", step: 0.5 },
    vt:   { label: "V_T", unit: "V",     step: 0.5 },
    k:    { label: "K", unit: "mA/V²",   step: 0.1 },
  };
  const ORDER = ["vdd", "rd", "rs", "r1", "r2", "vg", "idss", "vp", "vt", "k"];

  const DEFAULTS = {
    vdd: 15, rd: 2, rs: 1, r1: 400, r2: 100,
    vg: 0, idss: 8, vp: -4, vt: 2, k: 1,
  };

  const state = { device: "jfet", bias: "self", params: Object.assign({}, DEFAULTS) };

  const el = (id) => document.getElementById(id);
  const deviceLabel = Object.fromEntries(boot.devices.map((d) => [d.value, d.label]));
  const biasLabel = Object.fromEntries(boot.biases.map((b) => [b.value, b.label]));

  // ---- Build DOM ----
  const caseSelect = el("caseSelect");
  const caseCodes = Object.keys(boot.cases).sort();
  caseCodes.forEach((code) => {
    const c = boot.cases[code];
    const opt = document.createElement("option");
    opt.value = code;
    opt.textContent = code + " · " + deviceLabel[c.device] + " · " + biasLabel[c.bias];
    caseSelect.appendChild(opt);
  });

  const deviceSelect = el("deviceSelect");
  boot.devices.forEach((d) => {
    const opt = document.createElement("option");
    opt.value = d.value;
    opt.textContent = d.label;
    deviceSelect.appendChild(opt);
  });

  const biasSelect = el("biasSelect");

  const paramGrid = el("paramGrid");
  ORDER.forEach((key) => {
    const meta = FIELDS[key];
    const wrap = document.createElement("label");
    wrap.className = "field";
    wrap.id = "wrap_" + key;
    const span = document.createElement("span");
    span.textContent = meta.label + " (" + meta.unit + ")";
    const input = document.createElement("input");
    input.type = "number";
    input.step = String(meta.step);
    input.id = "f_" + key;
    input.addEventListener("input", () => {
      const v = parseFloat(input.value);
      if (!Number.isNaN(v)) state.params[key] = v;
      renderSchematic();
      scheduleCompute();
    });
    wrap.appendChild(span);
    wrap.appendChild(input);
    paramGrid.appendChild(wrap);
  });

  function supportedBiases(device) {
    return boot.supported.filter((c) => c.device === device).map((c) => c.bias);
  }

  function fillBiasOptions() {
    const allowed = supportedBiases(state.device);
    biasSelect.innerHTML = "";
    allowed.forEach((b) => {
      const opt = document.createElement("option");
      opt.value = b;
      opt.textContent = biasLabel[b];
      biasSelect.appendChild(opt);
    });
    if (!allowed.includes(state.bias)) state.bias = allowed[0];
    biasSelect.value = state.bias;
  }

  function visibleFields(device, bias) {
    const set = new Set(["vdd", "rd"]);
    if (device === "emosfet") { set.add("vt"); set.add("k"); }
    else { set.add("idss"); set.add("vp"); }
    if (bias === "fixed") { set.add("vg"); }
    else if (bias === "self") { set.add("rs"); }
    else if (bias === "divider") { set.add("r1"); set.add("r2"); set.add("rs"); }
    else if (bias === "feedback") { set.add("rs"); }
    return set;
  }

  function canonicalizeParams() {
    // Fixed Bias in this lab is Source-grounded: R_S is not a circuit parameter.
    if (state.bias === "fixed") state.params.rs = 0;
  }

  function refreshVisibility() {
    const vis = visibleFields(state.device, state.bias);
    ORDER.forEach((key) => {
      el("wrap_" + key).classList.toggle("hidden", !vis.has(key));
    });
  }

  function writeParamsToInputs() {
    ORDER.forEach((key) => {
      el("f_" + key).value = state.params[key];
    });
  }

  function applyCase(code) {
    const c = boot.cases[code];
    if (!c) return;
    state.device = c.device;
    state.bias = c.bias;
    state.params = Object.assign({}, DEFAULTS);
    Object.keys(c).forEach((k) => {
      if (k !== "device" && k !== "bias") state.params[k] = c[k];
    });
    deviceSelect.value = state.device;
    fillBiasOptions();
    canonicalizeParams();
    refreshVisibility();
    writeParamsToInputs();
    renderSchematic();
    compute();
  }

  // ---- Events ----
  function codeForPair(device, bias) {
    return caseCodes.find((code) => {
      const c = boot.cases[code];
      return c.device === device && c.bias === bias;
    });
  }

  function applyPairCase() {
    // Selecting Device/Bias loads the reference case for that pair so the
    // result label (EE01-EE09) always matches the parameters actually used.
    const code = codeForPair(state.device, state.bias);
    if (code) {
      caseSelect.value = code;
      applyCase(code);
    } else {
      canonicalizeParams();
      refreshVisibility();
      writeParamsToInputs();
      renderSchematic();
      scheduleCompute();
    }
  }

  caseSelect.addEventListener("change", () => applyCase(caseSelect.value));

  deviceSelect.addEventListener("change", () => {
    state.device = deviceSelect.value;
    fillBiasOptions();
    applyPairCase();
  });

  biasSelect.addEventListener("change", () => {
    state.bias = biasSelect.value;
    applyPairCase();
  });

  el("computeBtn").addEventListener("click", () => compute());

  el("resetBtn").addEventListener("click", () => {
    const code = caseSelect.value;
    applyCase(code);
  });

  let debounceTimer = null;
  function scheduleCompute() {
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(compute, 220);
  }

  // ---- Schematic (inline SVG that follows device, bias and live inputs) ----
  function fmtNum(x) {
    if (!isFinite(x)) return "?";
    return String(Math.round(x * 1000) / 1000);
  }

  function svgWire(x1, y1, x2, y2, extra) {
    return `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="#103658" stroke-width="2" stroke-linecap="round"${extra || ""}/>`;
  }
  function svgLabel(x, y, text, anchor, cls) {
    return `<text x="${x}" y="${y}" text-anchor="${anchor || "start"}" class="${cls || "lbl"}">${text}</text>`;
  }
  function svgResistorV(x, y1, y2) {
    return `<rect x="${x - 8}" y="${y1}" width="16" height="${y2 - y1}" rx="1.5" fill="#fff" stroke="#103658" stroke-width="2"/>`;
  }
  function svgGround(x, y) {
    return svgWire(x, y, x, y + 7) +
      svgWire(x - 15, y + 7, x + 15, y + 7) +
      svgWire(x - 9, y + 13, x + 9, y + 13) +
      svgWire(x - 4, y + 19, x + 4, y + 19);
  }
  function svgDot(x, y) {
    return `<circle cx="${x}" cy="${y}" r="3.4" fill="#103658"/>`;
  }

  function svgDevice(device) {
    const x = 220;
    let s = "";
    if (device === "jfet") {
      // N-channel JFET: solid channel bar, gate arrow pointing into the channel
      s += svgWire(x, 122, x, 142) + svgWire(x, 220, x, 242);
      s += `<line x1="${x}" y1="140" x2="${x}" y2="222" stroke="#103658" stroke-width="3.4"/>`;
      s += svgWire(186, 180, 204, 180);
      s += `<polygon points="218,180 205,174 205,186" fill="#103658"/>`;
    } else {
      // MOSFET: insulated gate plate + segmented (e-MOSFET) or continuous (d-MOSFET) channel
      const segments = device === "dmosfet"
        ? [[140, 222]]
        : [[140, 162], [170, 192], [200, 222]];
      s += svgWire(x, 122, x, 140) + svgWire(x, 222, x, 242);
      segments.forEach(([a, b]) => {
        s += `<line x1="${x}" y1="${a}" x2="${x}" y2="${b}" stroke="#103658" stroke-width="3.4"/>`;
      });
      s += `<line x1="208" y1="160" x2="208" y2="200" stroke="#103658" stroke-width="2.8"/>`;
      s += svgWire(186, 180, 208, 180);
      // substrate arrow (inward = N-channel) tied to source
      s += svgWire(x, 181, 246, 181) + svgWire(246, 181, 246, 242);
      s += `<polygon points="229,181 241,175 241,187" fill="#103658"/>`;
      s += svgDot(246, 242);
    }
    s += svgLabel(194, 166, "G", "middle", "sym");
    s += svgLabel(231, 137, "D", "start", "sym");
    s += svgLabel(231, 236, "S", "start", "sym");
    return s;
  }

  const BIAS_CAPTIONS = {
    fixed: "V_GS = V_G (Fixed Bias: Source grounded, R_S = 0)",
    self: "V_G = 0 ผ่าน R_G (I_G = 0) → V_S = I_D·R_S → V_GS = −I_D·R_S",
    divider: "V_G = V_DD·R2/(R1+R2) → V_GS = V_G − I_D·R_S",
    feedback: "R_G ต่อ Drain→Gate (I_G ≈ 0 → V_G = V_D) → V_GS = V_DD − I_D·(R_D+R_S)",
  };

  function renderSchematic() {
    const d = state.device;
    const b = state.bias;
    const p = state.params;
    const xB = 300;
    const xG = 122;
    const parts = [];

    // Supply rail, drain resistor, drain node
    parts.push(svgWire(xG, 42, xB, 42));
    parts.push(svgWire(xB, 42, xB, 64));
    parts.push(svgResistorV(xB, 64, 104));
    parts.push(svgWire(xB, 104, xB, 122));
    parts.push(svgLabel(xB + 16, 88, `R_D = ${fmtNum(p.rd)} kΩ`));
    parts.push(svgLabel(xG + 4, 29, `V_DD = ${fmtNum(p.vdd)} V`, "start", "lbl strong"));
    parts.push(svgWire(220, 122, xB, 122));
    parts.push(svgDot(xB, 122));
    parts.push(svgLabel(254, 113, "V_D", "start", "lbl small"));

    // Source branch, source resistor (0 -> plain wire = source grounded), ground
    parts.push(svgWire(220, 242, xB, 242));
    parts.push(svgDot(xB, 242));
    if (p.rs > 0) {
      parts.push(svgWire(xB, 242, xB, 254));
      parts.push(svgResistorV(xB, 254, 294));
      parts.push(svgWire(xB, 294, xB, 304));
      parts.push(svgLabel(xB + 16, 278, `R_S = ${fmtNum(p.rs)} kΩ`));
    } else {
      parts.push(svgWire(xB, 242, xB, 304));
      parts.push(svgLabel(xB + 16, 268, "R_S = 0", "start", "lbl small"));
      parts.push(svgLabel(xB + 16, 282, "(source grounded)", "start", "lbl small"));
    }
    parts.push(svgGround(xB, 304));
    parts.push(svgLabel(254, 236, "V_S", "start", "lbl small"));

    // Device
    parts.push(svgDevice(d));

    // Gate network
    if (b === "fixed") {
      parts.push(svgWire(186, 180, xG, 180));
      parts.push(svgLabel(xG, 167, `V_G = ${fmtNum(p.vg)} V`, "middle", "lbl strong"));
      parts.push(svgWire(xG, 180, xG, 228));
      const posTop = p.vg >= 0;
      if (posTop) {
        parts.push(svgWire(xG - 16, 228, xG + 16, 228));
        parts.push(svgWire(xG - 9, 238, xG + 9, 238));
      } else {
        parts.push(svgWire(xG - 9, 228, xG + 9, 228));
        parts.push(svgWire(xG - 16, 238, xG + 16, 238));
      }
      parts.push(svgWire(xG, 238, xG, 304));
      parts.push(svgGround(xG, 304));
      parts.push(svgLabel(xG + 24, 233, posTop ? "+" : "−", "start", "lbl strong"));
      parts.push(svgLabel(xG + 24, 243, posTop ? "−" : "+", "start", "lbl strong"));
    } else if (b === "self") {
      parts.push(svgWire(186, 180, xG, 180));
      parts.push(svgLabel(xG, 167, "V_G = 0 V", "middle", "lbl strong"));
      parts.push(svgWire(xG, 180, xG, 206));
      parts.push(svgResistorV(xG, 206, 252));
      parts.push(svgWire(xG, 252, xG, 304));
      parts.push(svgGround(xG, 304));
      parts.push(svgLabel(xG + 16, 224, "R_G"));
      parts.push(svgLabel(xG + 16, 239, "I_G = 0", "start", "lbl small"));
    } else if (b === "divider") {
      parts.push(svgWire(xG, 42, xG, 64));
      parts.push(svgResistorV(xG, 64, 104));
      parts.push(svgWire(xG, 104, xG, 180));
      parts.push(svgLabel(xG - 14, 88, `R_1 = ${fmtNum(p.r1)} kΩ`, "end"));
      parts.push(svgWire(186, 180, xG, 180));
      parts.push(svgDot(xG, 180));
      parts.push(svgWire(xG, 180, xG, 206));
      parts.push(svgResistorV(xG, 206, 252));
      parts.push(svgWire(xG, 252, xG, 304));
      parts.push(svgGround(xG, 304));
      parts.push(svgLabel(xG - 14, 232, `R_2 = ${fmtNum(p.r2)} kΩ`, "end"));
      const vg = p.r1 + p.r2 > 0 ? p.vdd * p.r2 / (p.r1 + p.r2) : 0;
      parts.push(svgLabel(xG + 12, 201, `V_G = ${fmtNum(vg)} V`, "start", "lbl small"));
    } else {
      // feedback: R_G between drain and gate
      parts.push(svgWire(186, 180, xG, 180));
      parts.push(svgWire(xG, 180, xG, 162));
      parts.push(svgResistorV(xG, 128, 162));
      parts.push(svgWire(xG, 128, xG, 122));
      parts.push(svgWire(xG, 122, 220, 122));
      parts.push(svgDot(xG, 122));
      parts.push(svgLabel(xG - 14, 142, "R_G", "end"));
      parts.push(svgLabel(xG - 14, 157, "I_G ≈ 0", "end", "lbl small"));
      parts.push(svgLabel(xG + 14, 112, "V_G = V_D", "start", "lbl strong"));
    }

    parts.push(svgLabel(16, 341, `${deviceLabel[d]} · ${biasLabel[b]}`, "start", "lbl strong"));

    const svg =
      `<svg viewBox="0 0 460 350" role="img" aria-label="${deviceLabel[d]} ${biasLabel[b]} circuit schematic" xmlns="http://www.w3.org/2000/svg">` +
      `<rect x="0" y="0" width="460" height="350" fill="#f8fbfd"/>` +
      parts.join("") +
      `</svg>`;
    el("schematic").innerHTML = svg;
    el("schematicCaption").textContent =
      `${deviceLabel[d]} — ${BIAS_CAPTIONS[b]} · อุดมคติ DC: I_G = 0 ดังนั้น R_G ไม่มีผลต่อจุด Q (ใช้ยึดศักย์เกตเท่านั้น)`;
  }

  // ---- Render ----
  const statusClass = { valid: "valid", warning: "warning", cutoff: "cutoff", invalid: "invalid" };

  function fmt(x) { return Number(x).toFixed(3); }

  function clearOutputs() {
    ["mIdq", "mVgsq", "mVdsq", "mVg", "mVs", "mVd"].forEach((id) => { el(id).textContent = "—"; });
    el("statusBadge").textContent = "—";
    el("statusBadge").className = "badge";
    el("warningBox").classList.add("hidden");
    el("eqDevice").textContent = "—";
    el("eqBias").textContent = "—";
    el("eqNodes").textContent = "—";
    el("eqRegion").textContent = "—";
    el("plotTransfer").removeAttribute("src");
    el("plotLoadline").removeAttribute("src");
  }

  function render(data) {
    const errorBox = el("errorBox");
    if (!data.ok) {
      errorBox.textContent = (data.errors || ["Unknown error"]).join(" ");
      errorBox.classList.remove("hidden");
      clearOutputs();
      el("resultCase").textContent = "—";
      return;
    }
    errorBox.classList.add("hidden");

    el("resultCase").textContent = (data.case || "") + " · " + deviceLabel[data.device] + " · " + biasLabel[data.bias];
    el("mIdq").textContent = fmt(data.idq_mA);
    el("mVgsq").textContent = fmt(data.vgsq_V);
    el("mVdsq").textContent = fmt(data.vdsq_V);
    el("mVg").textContent = fmt(data.vg_V);
    el("mVs").textContent = fmt(data.vs_V);
    el("mVd").textContent = fmt(data.vd_V);

    const badge = el("statusBadge");
    badge.textContent = data.status_label;
    badge.className = "badge " + (statusClass[data.status] || "");

    const warnBox = el("warningBox");
    if (data.warnings && data.warnings.length) {
      warnBox.innerHTML = "";
      data.warnings.forEach((w) => {
        const p = document.createElement("p");
        p.textContent = "⚠ " + w;
        warnBox.appendChild(p);
      });
      warnBox.classList.remove("hidden");
    } else {
      warnBox.classList.add("hidden");
    }

    const eq = data.equations || {};
    el("eqDevice").textContent = eq.device || "—";
    el("eqBias").textContent = eq.bias || "—";
    el("eqNodes").textContent = eq.nodes || "—";
    el("eqRegion").textContent = eq.region || "—";

    const plots = data.plots || {};
    el("plotTransfer").src = "data:image/png;base64," + plots.transfer;
    el("plotLoadline").src = "data:image/png;base64," + plots.loadline;
  }

  // Serialize requests so a slow earlier response can never overwrite a newer one.
  let inFlight = false;
  let pendingCompute = false;
  let requestSeq = 0;

  async function compute() {
    if (inFlight) {
      pendingCompute = true;
      return;
    }
    inFlight = true;
    const mySeq = ++requestSeq;
    const btn = el("computeBtn");
    btn.disabled = true;
    btn.textContent = "กำลังคำนวณ…";
    try {
      const res = await fetch("/api/solve", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ device: state.device, bias: state.bias, params: state.params }),
      });
      const data = await res.json();
      if (mySeq === requestSeq) render(data);
    } catch (err) {
      const errorBox = el("errorBox");
      errorBox.textContent = "Cannot reach the analyzer server: " + err;
      errorBox.classList.remove("hidden");
    } finally {
      inFlight = false;
      btn.disabled = false;
      btn.textContent = "คำนวณ Q-point";
      if (pendingCompute) {
        pendingCompute = false;
        compute();
      }
    }
  }

  // ---- Init: start on EE02 (continuity with Lab 5) ----
  caseSelect.value = boot.cases["EE02"] ? "EE02" : caseCodes[0];
  applyCase(caseSelect.value);
})();
