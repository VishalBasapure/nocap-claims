// NoCap Claims front end. Vanilla JS, no build step. All text is inserted with textContent (no innerHTML from data).
const $ = (s) => document.querySelector(s);
const state = { files: [], extract: null, result: null, lang: "en", translations: {}, offices: [] };

const T = {
  kn: {
    tagline: "ನಿಮ್ಮ ಕ್ಲೇಮ್ ತಿರಸ್ಕರಿಸಲಾಗಿದೆಯೇ? ಅದನ್ನು ಮತ್ತೊಮ್ಮೆ ಪರಿಶೀಲಿಸೋಣ.",
    sub: "ವಿಮಾ ಕಂಪನಿಯ ಪತ್ರದ ಫೋಟೋ ತೆಗೆಯಿರಿ. ನಾವು ಅದನ್ನು IRDAI ನಿಯಮಗಳೊಂದಿಗೆ ಹೋಲಿಸಿ, ಮುಂದೆ ಏನು ಮಾಡಬೇಕು ಎಂದು ತಿಳಿಸುತ್ತೇವೆ.",
    s1: "ನಿಮ್ಮ ದಾಖಲೆಗಳು", coverq: "ನಿಮ್ಮ ಬಳಿ ಯಾವ ವಿಮೆ ಇದೆ?", c_private: "ವೈಯಕ್ತಿಕ / ಕುಟುಂಬ ಪಾಲಿಸಿ",
    c_employer: "ಉದ್ಯೋಗದಾತರ (ಗ್ರೂಪ್) ಪಾಲಿಸಿ", c_pmjay: "ಆಯುಷ್ಮಾನ್ ಭಾರತ್ (PM-JAY)",
    upload: "ತಿರಸ್ಕಾರ ಅಥವಾ ಸೆಟಲ್ಮೆಂಟ್ ಪತ್ರವನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ",
    upload2: "ಫೋಟೋ ಅಥವಾ PDF. ಪಾಲಿಸಿ ಶೆಡ್ಯೂಲ್ ಅಥವಾ ಆಸ್ಪತ್ರೆ ಬಿಲ್ ಇದ್ದರೆ ಸೇರಿಸಿ (ಗರಿಷ್ಠ 5).",
    consent: "ನಾನು ಒಪ್ಪುತ್ತೇನೆ: ನನ್ನ ದಾಖಲೆಗಳನ್ನು Google Gemini ಓದುತ್ತದೆ, ಅವುಗಳನ್ನು ಸಂಗ್ರಹಿಸುವುದಿಲ್ಲ. ಅನಾಮಧೇಯ ಅಂಕಿಅಂಶಗಳನ್ನು ಮಾತ್ರ ಇಡಲಾಗುತ್ತದೆ.",
    read: "ನನ್ನ ದಾಖಲೆಗಳನ್ನು ಓದಿ", s2: "ನಾವು ಓದಿದ್ದನ್ನು ಪರಿಶೀಲಿಸಿ",
    review: "ತಪ್ಪಿದ್ದರೆ ಸರಿಪಡಿಸಿ. ಖಚಿತವಿಲ್ಲದ ಕ್ಷೇತ್ರಗಳನ್ನು ಹೈಲೈಟ್ ಮಾಡಲಾಗಿದೆ.", check: "IRDAI ನಿಯಮಗಳೊಂದಿಗೆ ಪರಿಶೀಲಿಸಿ",
    s3: "ನಮ್ಮ ತೀರ್ಮಾನ", listen: "ಕೇಳಿ", why: "ಏಕೆ", next: "ಮುಂದೆ ಏನು ಮಾಡಬೇಕು", letter: "ನಿಮ್ಮ ಮೇಲ್ಮನವಿ ಪತ್ರ",
    approve: "ಈ ಪತ್ರದ ಪ್ರತಿಯೊಂದು ಹೆಸರು, ದಿನಾಂಕ ಮತ್ತು ಮೊತ್ತವನ್ನು ನಾನು ಪರಿಶೀಲಿಸಿದ್ದೇನೆ. ನಾನೇ ಕಳುಹಿಸುತ್ತೇನೆ.",
    copy: "ಪತ್ರವನ್ನು ಕಾಪಿ ಮಾಡಿ", gmail: "Gmail ಡ್ರಾಫ್ಟ್ ತೆರೆಯಿರಿ", download: ".txt ಡೌನ್‌ಲೋಡ್", restart: "ಇನ್ನೊಂದು ಕ್ಲೇಮ್ ಪರಿಶೀಲಿಸಿ",
  },
  hi: {
    tagline: "क्लेम रिजेक्ट हुआ? चलिए उसे दोबारा जाँचते हैं।",
    sub: "बीमा कंपनी के पत्र की फोटो लें। हम उसे IRDAI नियमों से मिलाकर बताएँगे कि आगे क्या करना है।",
    s1: "आपके दस्तावेज़", coverq: "आपके पास कौन-सा बीमा है?", c_private: "व्यक्तिगत / फैमिली पॉलिसी",
    c_employer: "कंपनी (ग्रुप) पॉलिसी", c_pmjay: "आयुष्मान भारत (PM-JAY)",
    upload: "रिजेक्शन या सेटलमेंट पत्र अपलोड करें",
    upload2: "फोटो या PDF। पॉलिसी शेड्यूल या अस्पताल का बिल हो तो जोड़ें (अधिकतम 5)।",
    consent: "मैं सहमत हूँ: मेरे दस्तावेज़ Google Gemini पढ़ेगा, उन्हें सेव नहीं किया जाएगा। सिर्फ़ गुमनाम आँकड़े रखे जाते हैं।",
    read: "मेरे दस्तावेज़ पढ़ें", s2: "हमने जो पढ़ा, उसे जाँचें",
    review: "जो गलत हो उसे ठीक करें। जिन पर हमें भरोसा नहीं था, वे हाइलाइट हैं।", check: "IRDAI नियमों से जाँचें",
    s3: "हमारा फ़ैसला", listen: "सुनें", why: "क्यों", next: "आगे क्या करें", letter: "आपका अपील पत्र",
    approve: "मैंने इस पत्र के हर नाम, तारीख और रकम की जाँच कर ली है। मैं इसे खुद भेजूँगा/भेजूँगी।",
    copy: "पत्र कॉपी करें", gmail: "Gmail ड्राफ्ट खोलें", download: ".txt डाउनलोड करें", restart: "दूसरा क्लेम जाँचें",
  },
};
const EN = {};
document.querySelectorAll("[data-i18n]").forEach((el) => (EN[el.dataset.i18n] = el.textContent));
function applyLang() {
  const dict = T[state.lang] || EN;
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    el.textContent = dict[el.dataset.i18n] || EN[el.dataset.i18n];
  });
  document.documentElement.lang = state.lang;
}
$("#lang").addEventListener("change", async (e) => {
  state.lang = e.target.value;
  applyLang();
  if (state.result) {
    await translateAndRenderResult();
  }
});

// ---------------------------------------------------------------- step 1
function el(tag, attrs = {}, text) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "class") n.className = v; else if (v !== undefined && v !== null) n.setAttribute(k, v);
  }
  if (text !== undefined) n.textContent = text;
  return n;
}
function refreshFiles() {
  const ul = $("#filelist"); ul.replaceChildren();
  state.files.forEach((f, i) => {
    const li = el("li", {}, `📄 ${f.name} (${Math.round(f.size / 1024)} KB) `);
    const x = el("button", { class: "chip", type: "button" }, "remove");
    x.onclick = () => { state.files.splice(i, 1); refreshFiles(); };
    li.append(x); ul.append(li);
  });
  $("#btnExtract").disabled = !(state.files.length && $("#consent").checked);
}
$("#files").addEventListener("change", (e) => { state.files = [...state.files, ...e.target.files].slice(0, 5); refreshFiles(); });
$("#consent").addEventListener("change", refreshFiles);
document.querySelectorAll("[data-sample]").forEach((b) => b.addEventListener("click", async () => {
  const r = await fetch(`/samples/${b.dataset.sample}`);
  const blob = await r.blob();
  state.files = [new File([blob], b.dataset.sample, { type: blob.type || "image/png" })];
  refreshFiles();
}));

function busy(btn, on, label) {
  btn.disabled = on;
  if (on) { btn.dataset.label = btn.textContent; btn.replaceChildren(el("span", { class: "spinner" }), document.createTextNode(label)); }
  else btn.textContent = btn.dataset.label || btn.textContent;
}

$("#btnExtract").addEventListener("click", async () => {
  $("#err1").textContent = "";
  const fd = new FormData();
  state.files.forEach((f) => fd.append("files", f));
  fd.append("cover_type", document.querySelector("input[name=cover]:checked").value);
  fd.append("consent", "true");
  busy($("#btnExtract"), true, "Reading with Gemini…");
  try {
    const r = await fetch("/api/extract", { method: "POST", body: fd });
    const j = await r.json();
    if (!r.ok) throw new Error(j.detail || "Something went wrong");
    state.extract = j;
    renderReview();
    $("#step2").classList.remove("hidden");
    $("#step2").scrollIntoView({ behavior: "smooth" });
  } catch (e) { $("#err1").textContent = e.message; }
  finally { busy($("#btnExtract"), false); refreshFiles(); }
});

// ---------------------------------------------------------------- step 2
const CATS = [
  ["non_disclosure", "Non-disclosure of a pre-existing disease"], ["ped_waiting", "Pre-existing disease waiting period"],
  ["specific_waiting", "Waiting period for a specific treatment"], ["initial_waiting", "Initial 30-day waiting period"],
  ["deduction", "Partly paid / deductions"], ["exclusion", "Treatment excluded"], ["medical_necessity", "'Hospitalisation not needed'"],
  ["documentation", "Missing / late documents"], ["policy_lapsed", "Policy lapsed"], ["fraud_alleged", "Insurer alleges fraud"],
  ["other", "Other / not sure"],
];
const FIELDS = [
  ["rejection_category", "Why the insurer rejected it", "select", CATS],
  ["rejection_reason_text", "Reason as written in the letter", "textarea"],
  ["rejection_clause_cited", "Clause cited (if any)", "text"],
  ["insurer", "Insurer", "text"], ["product_name", "Plan name", "text"], ["uin", "Product UIN (on policy schedule)", "text"],
  ["patient_name", "Patient name", "text"], ["policy_number", "Policy number", "text"], ["claim_number", "Claim number", "text"],
  ["first_inception_date", "Covered continuously since (incl. portability)", "date"],
  ["current_policy_start", "Current policy year started", "date"], ["admission_date", "Admitted to hospital on", "date"],
  ["condition", "Illness / treatment", "text"], ["is_accident", "Caused by an accident?", "bool"],
  ["fraud_alleged", "Does the letter accuse you of fraud?", "bool"],
  ["ped_disclosed_at_purchase", "Did you declare this illness when buying?", "tri"],
  ["claim_amount", "Amount claimed (Rs)", "number"], ["amount_paid", "Amount paid by insurer (Rs)", "number"],
  ["sum_insured", "Sum insured (Rs)", "number"], ["sum_insured_enhanced_on", "Sum insured last increased on", "date"],
  ["sum_insured_before_enhancement", "Sum insured before that increase (Rs)", "number"],
  ["eligible_room_rent_per_day", "Room rent allowed per day (Rs)", "number"], ["actual_room_rent_per_day", "Room rent you paid per day (Rs)", "number"],
  ["eligible_room_category", "Eligible room category (if capped by room type)", "text"], ["actual_room_category", "Room category occupied", "text"],
  ["rejection_date", "Date of insurer's letter", "date"], ["grievance_filed_date", "Complained to insurer on (if done)", "date"],
  ["grievance_reply_date", "Insurer replied to complaint on (if any)", "date"],
];
const KEY_FIELDS = new Set(["rejection_category", "rejection_reason_text", "rejection_clause_cited", "insurer", "uin",
  "first_inception_date", "admission_date", "condition", "claim_amount", "amount_paid", "fraud_alleged", "ped_disclosed_at_purchase"]);
const BILL_CATS = ["room", "nursing", "surgeon", "ot", "consultant", "pharmacy", "consumables", "implants", "diagnostics", "icu", "other"];

function renderReview() {
  const { facts, warnings, uncertain_fields: unsure, gate, policy } = state.extract;
  const w = $("#warnings"); w.replaceChildren();
  warnings.forEach((m) => w.append(el("li", {}, m)));
  if (policy && policy.product) {
    const src = policy.source === "google_search" ? " [fetched via Google Search]" : "";
    w.append(el("li", {}, `Policy matched: ${policy.product} (${policy.uin || "UIN pending"})${src}`));
  }
  const form = $("#factsForm"); form.replaceChildren();
  const more = el("details", { class: "wide" }); more.append(el("summary", {}, "More details (dates of complaints, room rent, sum insured…)"));
  const moreGrid = el("div", { class: "grid" }); more.append(moreGrid);
  for (const [key, label, type, opts] of FIELDS) {
    const lab = el("label", { class: (type === "textarea" ? "wide " : "") + (unsure.includes(key) || (key === "rejection_category" && gate && gate.needs_user_confirmation) ? "unsure" : "") });
    let text = label;
    if (key === "rejection_category" && gate) text += ` (we're ${Math.round((gate.confidence || 0) * 100)}% sure)`;
    lab.append(el("span", {}, text));
    let input;
    if (type === "select") { input = el("select"); opts.forEach(([v, t]) => input.append(el("option", { value: v }, t))); input.value = facts[key]; }
    else if (type === "bool") { input = el("select"); input.append(el("option", { value: "false" }, "No"), el("option", { value: "true" }, "Yes")); input.value = String(!!facts[key]); }
    else if (type === "tri") { input = el("select"); input.append(el("option", { value: "" }, "Don't know"), el("option", { value: "true" }, "Yes, declared"), el("option", { value: "false" }, "No")); input.value = facts[key] === null || facts[key] === undefined ? "" : String(facts[key]); }
    else if (type === "textarea") { input = el("textarea", { rows: 2 }); input.value = facts[key] || ""; }
    else { input = el("input", { type }); input.value = facts[key] ?? ""; if (type === "number" && !facts[key]) input.value = ""; }
    input.dataset.key = key; input.dataset.type = type;
    lab.append(input);
    if (KEY_FIELDS.has(key) || unsure.includes(key)) form.append(lab); else moreGrid.append(lab);
  }
  form.append(more);
  const tb = $("#billTable tbody"); tb.replaceChildren();
  (facts.bill_items || []).forEach(addBillRow);
}
function addBillRow(item = { description: "", category: "other", billed: 0, deducted: 0 }) {
  const tr = el("tr");
  const d = el("input", { value: item.description || "" });
  const c = el("select"); BILL_CATS.forEach((x) => c.append(el("option", { value: x }, x))); c.value = item.category || "other";
  const b = el("input", { type: "number", value: item.billed || 0 });
  const x = el("input", { type: "number", value: item.deducted || 0 });
  const rm = el("button", { type: "button", class: "chip" }, "✕"); rm.onclick = () => tr.remove();
  [d, c, b, x, rm].forEach((n) => { const td = el("td"); td.append(n); tr.append(td); });
  $("#billTable tbody").append(tr);
}
$("#addBill").addEventListener("click", () => addBillRow());

function collectFacts() {
  const f = { ...state.extract.facts };
  document.querySelectorAll("#factsForm [data-key]").forEach((i) => {
    const k = i.dataset.key, t = i.dataset.type, v = i.value;
    if (t === "number") f[k] = v === "" ? 0 : Number(v);
    else if (t === "date") f[k] = v || null;
    else if (t === "bool") f[k] = v === "true";
    else if (t === "tri") f[k] = v === "" ? null : v === "true";
    else f[k] = v;
  });
  if (f.rejection_category === "fraud_alleged") f.fraud_alleged = true;
  f.bill_items = [...document.querySelectorAll("#billTable tbody tr")].map((tr) => {
    const [d, c, b, x] = tr.querySelectorAll("input, select");
    return { description: d.value, category: c.value, billed: Number(b.value || 0), deducted: Number(x.value || 0) };
  }).filter((r) => r.billed || r.deducted || r.description);
  return f;
}

$("#btnAnalyze").addEventListener("click", async () => {
  $("#err2").textContent = "";
  busy($("#btnAnalyze"), true, "Checking rules…");
  try {
    const confirmedFacts = collectFacts();
    state.confirmedFacts = confirmedFacts;
    const r = await fetch("/api/analyze", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ facts: confirmedFacts, gate: state.extract.gate, language: state.lang }),
    });
    const j = await r.json();
    if (!r.ok) throw new Error(typeof j.detail === "string" ? j.detail : "Please check the highlighted fields.");
    state.result = j;
    state.translations = {};
    if (state.lang !== "en") {
      await translateAndRenderResult();
    } else {
      renderResult();
    }
    $("#step3").classList.remove("hidden"); $("#step3").scrollIntoView({ behavior: "smooth" });
    loadInsights();
  } catch (e) { $("#err2").textContent = e.message; }
  finally { busy($("#btnAnalyze"), false); }
});

// ---------------------------------------------------------------- step 3
const TIER = { strong_case: "Strong case", worth_checking: "Worth challenging", looks_valid: "Looks valid", needs_human: "Needs a human expert" };
const STATUS = { challengeable: "Challengeable", valid: "Rejection valid here", needs_info: "Need info", stop: "Stop", info: "Info",
  do_now: "Do now", waiting: "Waiting", upcoming: "Later", done: "Done", expired: "Deadline passed", not_applicable: "Not applicable" };
const inr = (x) => "Rs " + Math.round(x).toLocaleString("en-IN");
const fmt = (d) => d ? new Date(d + "T00:00:00").toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" }) : "";

async function translateAndRenderResult() {
  const lang = state.lang;
  if (lang === "en") {
    $("#translateStatus").textContent = "";
    renderResult();
    return;
  }
  if (state.translations[lang]) {
    renderResult(state.translations[lang]);
    return;
  }
  const { verdict: v, summary_en, summary_local, missing_info } = state.result;
  $("#translateStatus").textContent = "· Translating…";
  try {
    const r = await fetch("/api/translate", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        language: lang,
        headline: v.headline,
        summary: summary_en || summary_local || v.headline,
        findings: v.findings.map((f) => ({ title: f.title, explanation: f.explanation })),
        next_actions: v.next_actions,
        escalation: v.escalation.map((s) => ({ title: s.title, note: s.note || "" })),
        missing_info: missing_info || [],
      }),
    });
    if (r.ok) {
      state.translations[lang] = await r.json();
      $("#translateStatus").textContent = "";
      renderResult(state.translations[lang]);
      return;
    }
  } catch { /* fall back to base result */ }
  $("#translateStatus").textContent = "";
  renderResult();
}

function renderResult(tr = null) {
  const { verdict: v, summary_en, summary_local, letter, letter_source, missing_info, calendar_links } = state.result;
  const headlineText = (tr && tr.headline) || v.headline;
  const box = $("#verdict"); box.className = `verdict v-${v.tier}`;
  box.replaceChildren(el("span", { class: "label" }, TIER[v.tier]), document.createTextNode(headlineText));
  $("#summaryLocal").textContent = (tr && tr.summary) || ((state.lang !== "en" && summary_local) ? summary_local : (summary_en || summary_local || v.headline));

  const fs = $("#findings"); fs.replaceChildren();
  v.findings.forEach((f, idx) => {
    const tf = tr && tr.findings && tr.findings[idx];
    const card = el("div", { class: "finding" });
    const h = el("h4"); h.append(el("span", { class: `pill p-${f.status}` }, STATUS[f.status] || f.status), document.createTextNode((tf && tf.title) || f.title));
    card.append(h, el("p", {}, (tf && tf.explanation) || f.explanation));
    if (f.amount_at_stake > 0) card.append(el("p", { class: "amount" }, `At stake: ${inr(f.amount_at_stake)}`));
    if (f.calculation) card.append(el("div", { class: "calc" }, f.calculation));
    if (f.source_url) { const a = el("a", { href: f.source_url, target: "_blank", rel: "noopener" }, "Rule source ↗"); const p = el("p", { class: "small" }); p.append(a); card.append(p); }
    fs.append(card);
  });

  const acts = $("#actions"); acts.replaceChildren();
  const actList = (tr && tr.next_actions && tr.next_actions.length === v.next_actions.length) ? tr.next_actions : v.next_actions;
  actList.forEach((a) => acts.append(el("li", {}, a)));

  const tl = $("#timeline"); tl.replaceChildren();
  v.escalation.forEach((s, idx) => {
    const ts = tr && tr.escalation && tr.escalation[idx];
    const li = el("li"); const st = el("strong");
    st.append(el("span", { class: `pill p-${s.status}` }, STATUS[s.status] || s.status), document.createTextNode(`${s.order}. ${(ts && ts.title) || s.title}`));
    li.append(st, el("span", { class: "small muted" }, s.where));
    const dates = [s.opens_on && `opens ${fmt(s.opens_on)}`, s.deadline && `deadline ${fmt(s.deadline)}`].filter(Boolean).join(" · ");
    if (dates) li.append(el("div", { class: "small" }, dates));
    const noteText = (ts && ts.note) || s.note;
    if (noteText) li.append(el("div", { class: "small muted" }, noteText));
    tl.append(li);
  });

  // Google Calendar reminder deep links
  const calBox = $("#calendarLinks"); calBox.replaceChildren();
  if (calendar_links && calendar_links.length) {
    calBox.classList.remove("hidden");
    calendar_links.forEach((c) => {
      calBox.append(el("a", { href: c.url, target: "_blank", rel: "noopener", class: "ghost link-btn" }, `📅 ${c.label} ↗`));
    });
  } else {
    calBox.classList.add("hidden");
  }

  // Ombudsman Google Maps locator (hidden for PM-JAY / needs_human)
  const hasOmb = v.escalation.some((s) => s.title.includes("Ombudsman") && s.status !== "not_applicable");
  if (hasOmb && state.offices.length) {
    $("#ombudsmanBox").classList.remove("hidden");
  } else {
    $("#ombudsmanBox").classList.add("hidden");
  }

  if (letter) {
    $("#letterBox").classList.remove("hidden");
    if (!tr) $("#letter").value = letter;
    $("#letterSource").textContent = letter_source === "template"
      ? "Gemini was unavailable, so this letter was built from our rules template. Check it carefully."
      : "Drafted by Gemini 4 from the rule checks above (personal IDs were redacted before AI drafting & restored locally). Edit anything before sending.";
  } else $("#letterBox").classList.add("hidden");
  if (!tr) {
    $("#approve").checked = false;
    $("#btnCopy").disabled = $("#btnGmail").disabled = $("#btnDownload").disabled = true;
  }
  const mi = $("#missing"); mi.replaceChildren();
  const miList = (tr && tr.missing_info && tr.missing_info.length === (missing_info || []).length) ? tr.missing_info : (missing_info || []);
  miList.forEach((m) => mi.append(el("li", {}, `Would help: ${m}`)));
  const dc = $("#disclaimers"); dc.replaceChildren(); v.disclaimers.forEach((d) => dc.append(el("li", {}, d)));
}

$("#approve").addEventListener("change", (e) => {
  $("#btnCopy").disabled = $("#btnGmail").disabled = $("#btnDownload").disabled = !e.target.checked;
});
$("#btnCopy").addEventListener("click", async () => {
  await navigator.clipboard.writeText($("#letter").value);
  $("#btnCopy").textContent = "Copied ✓";
});
$("#btnGmail").addEventListener("click", () => {
  const f = state.confirmedFacts || (state.extract && state.extract.facts) || {};
  const to = (state.result && state.result.gro_email) || "";
  const subj = `Request to review claim decision - Policy ${f.policy_number || ""} Claim ${f.claim_number || ""}`.trim();
  const body = $("#letter").value;
  const url = `https://mail.google.com/mail/?view=cm&fs=1&to=${encodeURIComponent(to)}&su=${encodeURIComponent(subj)}&body=${encodeURIComponent(body)}`;
  window.open(url, "_blank", "noopener");
});
$("#btnDownload").addEventListener("click", () => {
  const a = el("a", { href: URL.createObjectURL(new Blob([$("#letter").value], { type: "text/plain" })), download: "nocap-appeal-letter.txt" });
  a.click();
});
$("#btnListen").addEventListener("click", async () => {
  const text = $("#summaryLocal").textContent; if (!text) return;
  busy($("#btnListen"), true, "…");
  try {
    const r = await fetch("/api/speak", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text, language: state.lang }) });
    if (!r.ok) throw new Error("tts");
    const j = await r.json(); const p = $("#player"); p.src = `data:${j.mime};base64,${j.audio_b64}`; await p.play();
  } catch {
    const u = new SpeechSynthesisUtterance(text); u.lang = { kn: "kn-IN", hi: "hi-IN" }[state.lang] || "en-IN"; speechSynthesis.speak(u);
  } finally { busy($("#btnListen"), false); }
});
$("#btnRestart").addEventListener("click", () => location.reload());

async function loadOffices() {
  try {
    state.offices = await (await fetch("/api/ombudsman-offices")).json();
    const sel = $("#ombudsmanCity"); sel.replaceChildren();
    state.offices.forEach((o, i) => sel.append(el("option", { value: String(i) }, `${o.city} (${o.jurisdiction})`)));
    const show = () => {
      const o = state.offices[Number(sel.value) || 0];
      if (!o) return;
      $("#ombudsmanAddr").textContent = o.address;
      $("#ombudsmanMap").href = o.maps_url;
    };
    sel.addEventListener("change", show);
    show();
  } catch { /* ignore */ }
}

async function loadInsights() {
  try {
    const j = await (await fetch("/api/insights")).json();
    const box = $("#insights"); box.replaceChildren();
    if (!j.cases) { box.textContent = "No checks yet in this session."; return; }
    box.append(el("p", {}, `${j.cases} checks · ${Math.round((j.share_challengeable || 0) * 100)}% had grounds to challenge`));
    const ul = el("ul"); Object.entries(j.by_category).forEach(([k, n]) => ul.append(el("li", {}, `${k.replace("_", " ")}: ${n}`)));
    box.append(ul);
  } catch { /* ignore */ }
}
applyLang(); loadOffices(); loadInsights();
