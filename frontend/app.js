// Coinfidential web UI. Plain JavaScript that calls the same REST API as Bruno and the tests.
// Tokens are only kept in the input boxes of this tab. They are never stored or logged.

const $ = (id) => document.getElementById(id);

// ---------- helpers ----------

function formatMoney(minor, currency) {
  if (minor === null || minor === undefined || minor === "") return "";
  const value = Number(minor);
  if (!Number.isInteger(value)) return "Whole numbers only";
  const symbol = currency === "USD" ? "$" : "₹";
  const sign = value < 0 ? "-" : "";
  const abs = Math.abs(value);
  return `${sign}${symbol}${Math.floor(abs / 100).toLocaleString("en-IN")}.${String(abs % 100).padStart(2, "0")}`;
}

function escapeHtml(text) {
  return String(text).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
}

function tokenFor(role) {
  return role === "admin" ? $("adminToken").value.trim() : $("userToken").value.trim();
}

function newKey() {
  if (window.crypto && crypto.randomUUID) return crypto.randomUUID();
  return "key-" + Date.now() + "-" + Math.random().toString(16).slice(2);
}

// Read a whole-number field. Returns NaN for anything else, so the API's own check is shown.
function intValue(id) {
  const raw = String($(id).value).trim();
  return /^-?\d+$/.test(raw) ? Number(raw) : NaN;
}

// ---------- API call with logging ----------

async function api(method, path, { role, body, idempotencyKey } = {}) {
  const headers = {};
  if (role) {
    const token = tokenFor(role);
    if (token) headers["Authorization"] = `Bearer ${token}`;
  }
  if (idempotencyKey) headers["Idempotency-Key"] = idempotencyKey;
  if (body !== undefined) headers["Content-Type"] = "application/json";

  let status = 0;
  let data = null;
  try {
    const response = await fetch(path, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
    status = response.status;
    const text = await response.text();
    try { data = text ? JSON.parse(text) : null; } catch { data = { raw: text }; }
  } catch (error) {
    data = { error: { code: "network_error", message: "Could not reach the server. Is uvicorn running?" } };
  }

  addLog(method, path, status, idempotencyKey, data);
  return { status, data, ok: status >= 200 && status < 300 };
}

function addLog(method, path, status, key, data) {
  const li = document.createElement("li");
  const ok = status >= 200 && status < 300;
  const time = new Date().toLocaleTimeString();
  li.innerHTML =
    `<div class="line"><span class="status ${ok ? "ok" : "bad"}">${status || "ERR"}</span>` +
    `<span>${escapeHtml(method)} ${escapeHtml(path)}</span>` +
    (key ? `<span class="hint">key ${escapeHtml(key)}</span>` : "") +
    `<span class="time">${time}</span></div>` +
    `<pre>${escapeHtml(JSON.stringify(data, null, 2))}</pre>`;
  $("log").prepend(li);
}

// Show a result box. `html` is already-escaped markup for success; errors use the API's error shape.
function show(boxId, result, html) {
  const box = $(boxId);
  box.className = "result " + (result.ok ? "ok" : "bad");
  if (result.ok) {
    box.innerHTML = html;
  } else {
    const err = (result.data && result.data.error) || {};
    box.innerHTML =
      `<div class="title">${result.status || "Error"} · ${escapeHtml(err.code || "error")}</div>` +
      `<div>${escapeHtml(err.message || "The request failed.")}</div>`;
  }
}

// ---------- health ----------

async function checkHealth() {
  const box = $("health");
  try {
    const response = await fetch("/health");
    const data = await response.json();
    const up = response.ok && data.status === "ok";
    box.className = "health " + (up ? "up" : "down");
    box.querySelector(".health-text").textContent = up ? "Server online" : "Server problem";
  } catch {
    box.className = "health down";
    box.querySelector(".health-text").textContent = "Server offline";
  }
}

// ---------- FR-1: create account ----------

$("createAccountForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  const wallets = [];
  if ($("accInrOn").checked) wallets.push({ currency: "INR", starting_balance: intValue("accInr") });
  if ($("accUsdOn").checked) wallets.push({ currency: "USD", starting_balance: intValue("accUsd") });

  const result = await api("POST", "/accounts", { role: "admin", body: { name: $("accName").value, wallets } });
  if (result.ok) {
    const rows = result.data.wallets.map((w) =>
      `<tr><td class="num">${w.wallet_id}</td><td>${w.currency}</td><td class="num">${w.balance}</td><td>${formatMoney(w.balance, w.currency)}</td></tr>`).join("");
    show("createAccountResult", result,
      `<div class="title">Account ${result.data.account_id} created</div>` +
      `<table><tr><th>Wallet</th><th>Currency</th><th>Minor units</th><th>Amount</th></tr>${rows}</table>` +
      `<p class="hint">Get a user token: <code>python scripts/issue_token.py --role user --account-id ${result.data.account_id}</code></p>`);
  } else {
    show("createAccountResult", result);
  }
});

// ---------- view wallet ----------

$("walletForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  const id = intValue("walletId");
  const result = await api("GET", `/wallets/${id}`, { role: $("walletAs").value });
  if (result.ok) {
    const w = result.data;
    show("walletResult", result,
      `<div class="title">Wallet ${w.wallet_id} · account ${w.account_id}</div>` +
      `<div>Balance <span class="num">${w.balance}</span> ${w.currency} = <strong>${formatMoney(w.balance, w.currency)}</strong></div>`);
  } else {
    show("walletResult", result);
  }
});

// ---------- FR-2 / FR-3: send money ----------

let lastTransfer = null; // the last request body, so "Retry with same key" sends it again unchanged

async function sendTransfer(body, key) {
  const result = await api("POST", "/transfers", { role: "user", body, idempotencyKey: key });
  if (result.ok) {
    const t = result.data;
    $("transferId").value = t.transfer_id;
    show("transferResult", result,
      `<div class="title">Transfer ${t.transfer_id}</div>` +
      `<div>${formatMoney(t.amount, t.currency)} from wallet ${t.from_wallet_id} to wallet ${t.to_wallet_id}</div>` +
      `<p class="hint">Key <code>${escapeHtml(key)}</code>. Retrying with it returns this same transfer.</p>`);
  } else {
    show("transferResult", result);
  }
}

$("transferForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  const body = { from_wallet_id: intValue("fromWallet"), to_wallet_id: intValue("toWallet"), amount: intValue("amount") };
  const key = $("idemKey").value.trim();
  lastTransfer = { body, key };
  await sendTransfer(body, key);
});

$("retrySame").addEventListener("click", async () => {
  if (!lastTransfer) {
    show("transferResult", { ok: false, status: "", data: { error: { code: "nothing_to_retry", message: "Send a transfer first." } } });
    return;
  }
  await sendTransfer(lastTransfer.body, lastTransfer.key);
});

$("newKey").addEventListener("click", () => { $("idemKey").value = newKey(); });

// ---------- FR-4: view and reverse ----------

$("transferLookupForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  const id = intValue("transferId");
  const result = await api("GET", `/transfers/${id}`, { role: $("transferAs").value });
  if (result.ok) {
    const t = result.data;
    const state = t.reversed_by ? `Reversed by transaction ${t.reversed_by}` : "Not reversed";
    show("transferLookupResult", result,
      `<div class="title">Transfer ${t.transfer_id}</div>` +
      `<div>${formatMoney(t.amount, t.currency)} from wallet ${t.from_wallet_id} to wallet ${t.to_wallet_id}</div>` +
      `<div>${state}</div>`);
  } else {
    show("transferLookupResult", result);
  }
});

$("reverseBtn").addEventListener("click", async () => {
  const id = intValue("transferId");
  const result = await api("POST", `/transfers/${id}/reversal`, { role: $("transferAs").value, idempotencyKey: newKey() });
  if (result.ok) {
    const r = result.data;
    show("transferLookupResult", result,
      `<div class="title">Reversal ${r.reversal_id}</div>` +
      `<div>${formatMoney(r.amount, r.currency)} moved back for transfer ${r.reverses}. The original transfer is unchanged.</div>`);
  } else {
    show("transferLookupResult", result);
  }
});

// ---------- FR-5: reconcile ----------

$("reconcileBtn").addEventListener("click", async () => {
  const result = await api("GET", "/admin/reconcile", { role: "admin" });
  if (!result.ok) {
    show("reconcileResult", result);
    return;
  }
  const r = result.data;
  const box = $("reconcileResult");
  if (r.balanced) {
    box.className = "result ok";
    box.innerHTML = `<div class="title">Balanced</div><div>No problems found. Checked at ${escapeHtml(r.checked_at)}.</div>`;
  } else {
    const rows = r.problems.map((p) => {
      const { check, ...rest } = p;
      const details = Object.entries(rest).map(([k, v]) => `${escapeHtml(k)}: ${escapeHtml(v)}`).join(", ");
      return `<tr><td>${escapeHtml(check)}</td><td>${details}</td></tr>`;
    }).join("");
    box.className = "result bad";
    box.innerHTML =
      `<div class="title">${r.problems.length} problem(s) found</div>` +
      `<table><tr><th>Check</th><th>Details</th></tr>${rows}</table>`;
  }
});

// ---------- small UI bits ----------

function updateMoneyHints() {
  document.querySelectorAll(".money").forEach((span) => {
    const input = $(span.dataset.for);
    const currency = span.dataset.for === "accUsd" ? "USD" : "INR";
    span.textContent = input.value === "" ? "" : `= ${formatMoney(input.value, currency)}`;
  });
}
document.querySelectorAll("input[type=number]").forEach((input) => input.addEventListener("input", updateMoneyHints));

$("showTokens").addEventListener("change", (event) => {
  const type = event.target.checked ? "text" : "password";
  $("adminToken").type = type;
  $("userToken").type = type;
});

$("clearLog").addEventListener("click", () => { $("log").innerHTML = ""; });

$("idemKey").value = newKey();
updateMoneyHints();
checkHealth();
setInterval(checkHealth, 15000);
