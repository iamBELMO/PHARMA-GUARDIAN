"use strict";
const $ = (id) => document.getElementById(id);
const esc = (value) =>
  String(value ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
let reviewerKey = "",
  currentMission = null,
  pollTimer = null,
  reviewTarget = null;
async function api(path, options = {}) {
  const headers = {
    ...(options.body && !options.raw
      ? { "Content-Type": "application/json" }
      : {}),
    ...(reviewerKey ? { Authorization: "Bearer " + reviewerKey } : {}),
    ...options.headers,
  };
  const res = await fetch("/api" + path, { ...options, headers });
  const result = await res.json();
  if (!res.ok)
    throw new Error(
      typeof result.detail === "string"
        ? result.detail
        : JSON.stringify(result.detail),
    );
  return result;
}
function message(text, error = false) {
  $("status").textContent = text;
  $("status").className = error ? "error" : "";
}
function safe(fn) {
  return async (...args) => {
    try {
      await fn(...args);
    } catch (e) {
      message(e.message, true);
    }
  };
}
async function health() {
  const h = await api("/health");
  const services = Object.values(h.services);
  $("health-count").textContent =
    services.filter((s) => s.status !== "unavailable").length + " / 3";
  $("as-of").textContent =
    "Simulation date: " + (h.services.inventory.as_of || "unavailable");
  showStress(JSON.parse(h.services.inventory.scenario || "null"));
  if (h.services.inventory.as_of)
    $("edit-expiry").value = h.services.inventory.as_of;
}
async function recent() {
  const list = await api("/missions");
  $("recent").innerHTML = list.length
    ? list
        .map(
          (m) =>
            `<button class="recent-link" data-mission="${esc(m.id)}"><b>${esc(m.goal)}</b><br><small>${esc(m.id)} · ${esc(m.status)}</small></button>`,
        )
        .join("")
    : '<p class="muted">No missions yet.</p>';
}
function metric(label, value) {
  return `<span>${esc(label)}<b>${esc(value ?? "—")}</b></span>`;
}
function renderProposals(proposals) {
  $("proposals").innerHTML = proposals.length
    ? proposals
        .map((item) => {
          const p = item.payload,
            r = p.evidence.risk || {};
          return `<article class="proposal ${esc(p.kind)}"><div class="panel-heading"><h3>${esc(p.kind.toUpperCase())} · ${esc(p.sku)} ${p.source ? esc(p.source) + " → " : ""}${esc(p.destination)}</h3><span class="pill">${esc(item.stale ? "Stale · replan" : item.status)}</span></div><p class="rationale">${esc(p.reason)}</p><div class="evidence-grid">${metric("PROPOSED UNITS", p.qty)}${metric("AVAILABLE", r.available)}${metric("DAILY DEMAND", r.daily_rate?.toFixed(2))}${metric("HORIZON", p.config.horizon + " days")}${metric("PROJECTED SHORTFALL", r.shortfall_units)}</div>${impactView(p)}<details><summary>Compare candidates & inspect evidence</summary><pre>${esc(JSON.stringify({ alternatives: p.alternatives, evidence: p.evidence, allocations: p.allocations, inventory_revision: p.inventory_revision, demand_revision: p.demand_revision }, null, 2))}</pre></details><p class="muted">${esc(item.id)} · Synthetic baseline; not a guarantee of supply. ${p.kind === "transfer" ? "Reserves batches only; no physical stock deduction." : ""}</p>${item.status === "pending" ? `<div class="actions"><button class="primary" data-review="approve" ${item.stale ? "disabled" : ""} data-id="${esc(item.id)}">${p.kind === "alert" ? "Acknowledge alert" : "Approve administrative order"}</button><button class="danger" data-review="reject" data-id="${esc(item.id)}">Reject</button></div>` : `<p><b>${esc(item.reviewer)}:</b> ${esc(item.reason)} ${item.order_id ? "<br>Order: <code>" + esc(item.order_id) + "</code>" : ""}</p>`}</article>`;
        })
        .join("")
    : '<div class="panel empty">No proposal for this mission. Inspect the trace for the result or blocking reason.</div>';
}
async function loadMission(id) {
  currentMission = id;
  clearTimeout(pollTimer);
  const m = await api("/missions/" + id);
  if (id !== currentMission) return;
  drawAgent(m);
  $("mission-title").textContent = id;
  $("mission-state").textContent = m.status.toUpperCase();
  $("config-summary").textContent =
    `${m.config.objective} · Branch ${m.config.branches.join(" + ")} · ${m.config.horizon} days · ${m.config.sku || "all SKUs"}`;
  $("trace").innerHTML = m.trace
    .map(
      (t) =>
        `<div class="trace-line"><time>${esc(new Date(t.at).toLocaleTimeString())}</time><b>${esc(t.kind)}</b><code>${esc(JSON.stringify(t.payload))}</code></div>`,
    )
    .join("");
  renderProposals(m.proposals);
  if (m.error) message(m.error, true);
  if (["queued", "investigating"].includes(m.status))
    pollTimer = setTimeout(() => safe(loadMission)(id), 200);
  else {
    $("run").disabled = false;
    await recent();
  }
}
$("mission-form").addEventListener(
  "submit",
  safe(async (e) => {
    e.preventDefault();
    const body = {
      goal: $("goal").value,
      unit_cost: Number($("unit-cost").value),
    };
    if ($("horizon").value) body.horizon = Number($("horizon").value);
    if ($("branch").value) body.branch = $("branch").value;
    if ($("sku").value.trim()) body.sku = $("sku").value.trim().toUpperCase();
    if ($("objective").value) body.objective = $("objective").value;
    $("run").disabled = true;
    try {
      const m = await api("/missions", {
        method: "POST",
        body: JSON.stringify(body),
      });
      message(
        "Investigation started. Orders remain blocked until human approval.",
      );
      await loadMission(m.id);
    } catch (e) {
      $("run").disabled = false;
      throw e;
    }
  }),
);
const examples = {
  canonical:
    "Protect both branches from stockouts and expiry risks for PG-001 over the next 30 days.",
  shortage:
    "Assess stockout exposure for Branch B for PG-002 over the next 14 days.",
  expiry: "Identify expiry waste in Branch A for PG-003 over the next 30 days.",
};
document.addEventListener(
  "click",
  safe(async (e) => {
    const ex = e.target.closest("[data-example]");
    if (ex) {
      $("suggestion").textContent = "";
      $("goal").value = examples[ex.dataset.example];
      for (const id of ["horizon", "branch", "sku", "objective"])
        $(id).value = "";
    }
    const m = e.target.closest("[data-mission]");
    if (m) await loadMission(m.dataset.mission);
    const r = e.target.closest("[data-review]");
    if (r) {
      if (!reviewerKey) {
        $("key-dialog").showModal();
        return;
      }
      reviewTarget = { id: r.dataset.id, decision: r.dataset.review };
      $("decision-title").textContent =
        r.dataset.review === "approve"
          ? "Approve / acknowledge proposal"
          : "Reject proposal";
      $("decision-detail").textContent =
        r.dataset.id + " · No physical inventory movement.";
      $("review-reason").value = "";
      $("confirm-decision").checked = false;
      $("decision-dialog").showModal();
    }
    const nav = e.target.closest("[data-view]");
    if (nav) {
      await showView(nav.dataset.view);
      window.scrollTo(0, 0);
    }
  }),
);
$("unlock").onclick = () => {
  $("key-dialog").showModal();
};
$("key-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  if (e.submitter?.value === "cancel") {
    $("key-dialog").close();
    return;
  }
  const candidate = $("reviewer-key").value.trim();
  const errorBox = $("key-error");
  const button = $("verify-key");
  reviewerKey = "";
  $("reviewer-state").textContent =
    "Reviewer locked. Verify the local key before making a decision.";
  $("unlock").textContent = "Unlock reviewer";
  errorBox.textContent = "";
  if (!/^[A-Za-z0-9_-]{32,128}$/.test(candidate)) {
    errorBox.textContent =
      "Paste the complete generated key from the terminal (usually 43 characters). Do not select a saved browser password.";
    return;
  }
  button.disabled = true;
  button.textContent = "Checking…";
  try {
    const result = await api("/auth/reviewer", {
      headers: { Authorization: "Bearer " + candidate },
    });
    if (result.authenticated !== true)
      throw new Error("Reviewer verification failed.");
    reviewerKey = candidate;
    $("reviewer-key").value = "";
    $("reviewer-state").textContent =
      "Reviewer verified by the server: demo-pharmacist. Each order still needs your explicit decision.";
    $("unlock").textContent = "Change reviewer key";
    $("key-dialog").close();
    message("Reviewer verified. Each decision requires explicit confirmation.");
  } catch (error) {
    errorBox.textContent =
      error.message === "reviewer credential required"
        ? "This key does not match the running server. Copy the current key from guardian.reviewer_key. If it still fails, run guardian.auth_check; do not reset your data."
        : "Could not verify the key: " + error.message;
  } finally {
    button.disabled = false;
    button.textContent = "Unlock";
  }
});
$("reviewer-key").addEventListener("input", () => {
  $("key-error").textContent = "";
  $("key-count").textContent =
    $("reviewer-key").value.trim().length + " characters pasted";
});
$("cancel-review").onclick = () => $("decision-dialog").close();
$("decision-form").addEventListener(
  "submit",
  safe(async (e) => {
    e.preventDefault();
    $("commit-review").disabled = true;
    try {
      const result = await api("/proposals/" + reviewTarget.id + "/review", {
        method: "POST",
        body: JSON.stringify({
          decision: reviewTarget.decision,
          reason: $("review-reason").value,
          confirm: $("confirm-decision").checked,
        }),
      });
      $("decision-dialog").close();
      message(
        result.order_id
          ? "Approved order persisted: " +
              result.order_id +
              " · Physical stock unchanged."
          : "Decision recorded: " + result.status + " · No order created.",
      );
      await loadMission(currentMission);
    } catch (error) {
      $("decision-dialog").close();
      throw error;
    } finally {
      $("commit-review").disabled = false;
    }
  }),
);
async function showView(view) {
  document
    .querySelectorAll(".view")
    .forEach((el) => el.classList.toggle("hidden", el.id !== "view-" + view));
  document
    .querySelectorAll(".nav")
    .forEach((el) => el.classList.toggle("active", el.dataset.view === view));
  $("page-title").textContent = document.querySelector(
    `[data-view="${view}"]`,
  ).textContent;
  if (view === "lab") prepareLab();
  if (view === "inventory") await loadInventory();
  if (view === "orders") await loadOrders();
  if (view === "audit") await loadAudit();
}
async function loadInventory() {
  const sku = $("inventory-sku").value.trim().toUpperCase();
  const s = await api(
    "/inventory" + (sku ? "?sku=" + encodeURIComponent(sku) : ""),
  );
  $("inventory-body").innerHTML = s.batches
    .map(
      (b) =>
        `<tr><td>${esc(b.id)}</td><td>${esc(b.branch)}</td><td>${esc(b.sku)}</td><td>${b.qty}</td><td>${b.reserved}</td><td class="${b.expiry <= s.meta.as_of ? "danger-text" : ""}">${esc(b.expiry)}</td></tr>`,
    )
    .join("");
}
$("inventory-load").onclick = safe(loadInventory);
function records(items, renderer) {
  return items.length
    ? items.map((x) => `<div class="record">${renderer(x)}</div>`).join("")
    : '<p class="muted">No records yet.</p>';
}
async function loadOrders() {
  const [orders, outbox, inbox] = await Promise.all([
    api("/orders"),
    api("/outbox"),
    api("/messages"),
  ]);
  $("orders").innerHTML = records(
    orders,
    (o) =>
      `<b>${esc(o.payload.kind.toUpperCase())} · ${esc(o.payload.sku)} · ${o.payload.qty} units → ${esc(o.payload.destination)}</b><br><code>${esc(o.id)}</code> · ${esc(o.status)}<br><small>${esc(o.created)} / ${esc(o.reviewer)}</small>`,
  );
  $("outbox").innerHTML = records(
    outbox,
    (o) =>
      `<code>${esc(o.order_id)}</code> · <b>${esc(o.status)}</b> · attempts ${o.attempts}`,
  );
  $("inbox").innerHTML = records(
    inbox,
    (o) => `<code>${esc(o.id)}</code><pre>${esc(o.payload)}</pre>`,
  );
}
async function loadAudit() {
  $("audit").innerHTML = records(
    await api("/audit"),
    (a) =>
      `<b>${esc(a.kind)}</b> · ${esc(a.at)}<br><code>${esc(a.subject)}</code><pre>${esc(JSON.stringify(a.payload))}</pre>`,
  );
}
$("retry-outbox").onclick = safe(async () => {
  await api("/outbox/retry", { method: "POST" });
  await loadOrders();
  message("Pending notifications retried.");
});
$("edit-form").addEventListener(
  "submit",
  safe(async (e) => {
    e.preventDefault();
    await api("/batches/" + encodeURIComponent($("edit-batch").value), {
      method: "PATCH",
      body: JSON.stringify({
        qty: Number($("edit-qty").value),
        expiry: $("edit-expiry").value,
      }),
    });
    await refreshEvidence("Synthetic batch updated.");
  }),
);
$("import-csv").onclick = safe(async () => {
  const file = $("csv-file").files[0];
  if (!file) throw new Error("Select a synthetic CSV file.");
  const result = await api("/import", {
    method: "POST",
    raw: true,
    headers: { "Content-Type": "text/plain" },
    body: await file.text(),
  });
  $("import-result").textContent = JSON.stringify(result, null, 2);
  await refreshEvidence("Demand import committed.");
});
safe(async () => {
  await health();
  await recent();
})();
