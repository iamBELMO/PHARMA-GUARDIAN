"use strict";
let selectedRun = null;
function stressLabel(s) {
  if (!s) return "Baseline";
  if (s.kind === "outage")
    return "All inventory reads suspended · restore baseline in Scenario lab";
  return (
    s.kind.toUpperCase() +
    (s.kind === "surge" ? " +" + s.percent + "%" : "") +
    " · " +
    s.sku +
    " / " +
    s.branch
  );
}
function showStress(s) {
  $("active-stress").hidden = !s;
  $("active-stress").textContent = "Scenario active · " + stressLabel(s);
}
function drawAgent(m) {
  selectedRun = m;
  const calls = m.trace.filter((t) => t.kind === "tool");
  const changes = m.trace.filter((t) => t.kind === "replan");
  const parent = changes.find((t) => t.payload.previous)?.payload;
  const pending = m.proposals.filter((x) => x.status === "pending").length;
  $("headline").textContent =
    {
      awaiting_approval: "Pharmacist decision required",
      reviewed: "Review complete",
      blocked: "Investigation blocked",
      failed: "Investigation failed",
      complete_no_action: "No action needed",
      interrupted: "Run interrupted",
    }[m.status] || "Investigating stock";
  $("brief").textContent = m.goal;
  $("signal").textContent = m.status.toUpperCase().replaceAll("_", " ");
  $("counts").innerHTML =
    metric("HTTP OK", calls.length) +
    metric("REPLANS", changes.length) +
    metric("PENDING", pending);
  $("rerun").disabled = ["queued", "investigating"].includes(m.status);
  const lines = [];
  for (const { kind, payload: p } of m.trace) {
    let title = "",
      detail = "";
    if (kind === "plan") {
      title = "Plan · " + p.objective;
      detail = "Branch " + p.branches.join(" + ") + " / " + p.horizon + " days";
    } else if (kind === "tool") {
      title = p.name + " " + (p.arguments.branch || "");
      detail = p.method + " " + p.status + " · " + p.duration_ms + " ms";
    } else if (kind === "assessment") {
      title = p.evaluated_skus + " SKUs assessed";
      detail =
        p.selected_count +
        " of " +
        p.candidate_count +
        " proposals prioritized";
    } else if (kind === "replan") {
      title = "Replan";
      detail = p.reason;
    } else if (kind === "scenario") {
      title = "Stress test";
      detail = stressLabel(p);
    } else if (kind === "tool_error") {
      title = p.name;
      detail = p.error + " · attempt " + p.attempt;
    } else if (p.message && kind !== "approval_gate") {
      title = kind;
      detail = p.message;
    } else continue;
    lines.push(
      '<div class="step ' +
        esc(kind) +
        '"><b>' +
        esc(title) +
        "</b><span>" +
        esc(detail) +
        "</span></div>",
    );
  }
  $("timeline").innerHTML = lines.join("");
  const actions = m.proposals.map(
    ({ payload: p }) => p.kind + " " + p.sku + " × " + p.qty,
  );
  $("compare-plan").innerHTML = parent
    ? "<p><b>Previous</b> &nbsp; " +
      esc(parent.prior_actions.join(" · ") || "No proposals") +
      "<br><b>Current</b> &nbsp; " +
      esc(actions.join(" · ") || m.status) +
      "</p>"
    : "";
}
function impactView(p) {
  const e = p.evidence;
  const branches = [
    [p.destination, e.risk],
    [p.destination === "A" ? "B" : "A", e.other_branch_risk],
  ].filter((x) => x[1]);
  const max = Math.max(
    1,
    ...branches.flatMap(([, r]) => [
      r.available,
      r.daily_rate * p.config.horizon,
    ]),
  );
  const plot = branches
    .map(([b, r]) => {
      const demand = Math.round(r.daily_rate * p.config.horizon);
      return `<div class="pair"><b>Branch ${esc(b)}</b><span>Usable</span><progress max="${max}" value="${r.available}"></progress><strong>${r.available}</strong>
    <span>Demand</span><progress class="demand" max="${max}" value="${demand}"></progress><strong>${demand}</strong></div>`;
    })
    .join("");
  const options = p.alternatives
    .map(
      (a) =>
        `<div class="choice"><b>${esc(a.kind.toUpperCase())} · ${a.feasible ? "Eligible up to " + a.max_qty : "Excluded"}</b><br>${esc(a.reason)}</div>`,
    )
    .join("");
  let result =
    '<div class="pairs">' +
    plot +
    '</div><div class="pairs">' +
    options +
    "</div>";
  const i = p.impact;
  if (!i) return result;
  result +=
    '<div class="impact"><div class="section-label">PROJECTED IMPACT / IF FULFILLED</div>';
  for (const [key, title] of [
    ["gap", "Destination shortage (units)"],
    ["cover", "Days before first shortage"],
    ["loss", "Expiry loss (units)"],
    ["at_risk", "Branches at risk"],
  ]) {
    result += `<div class="delta"><span>${title}</span><b>${i.before[key]}</b><span>→</span><strong>${i.after[key]}</strong></div>`;
  }
  return (
    result +
    `<p>Purchase spend · JOD 0 → ${i.cost.toFixed(2)} &nbsp; / &nbsp; Assumed JOD ${i.unit_cost.toFixed(2)} per unit. Transfer costs excluded.</p>
    <small>Single action · arrival after ${i.lead} days · loss & risk across ${i.branches} assessed branch(es). Excludes other drafts. No physical movement.</small></div>`
  );
}
function prepareLab() {
  $("lab-goal").textContent = selectedRun
    ? "Replan: " + selectedRun.goal
    : "No mission selected. Apply a scenario, then run a goal.";
  if (selectedRun?.config.sku) $("stress-sku").value = selectedRun.config.sku;
  if (selectedRun?.config.branches.length === 1)
    $("stress-branch").value = selectedRun.config.branches[0];
}
async function refreshEvidence(note) {
  await health();
  message(note);
  if (!currentMission) return;
  const next = await api("/missions/" + currentMission + "/replan", {
    method: "POST",
  });
  await showView("mission");
  await loadMission(next.id);
  $("view-mission").scrollIntoView();
}
window.addEventListener("DOMContentLoaded", () => {
  $("rerun").onclick = safe(() =>
    refreshEvidence("Checking current evidence. A new decision is required."),
  );
  $("randomize").onclick = () => {
    const pick = (n) => Math.floor(Math.random() * n);
    $("shock").selectedIndex = pick(4);
    $("stress-branch").selectedIndex = pick(2);
    $("percent").value = 1 + pick(500);
    $("stress-sku").value =
      selectedRun?.config.sku || "PG-" + String(1 + pick(200)).padStart(3, "0");
  };
  $("restore").onclick = () => {
    $("shock").value = "baseline";
    $("percent").value = 75;
    $("stress-sku").value = "PG-001";
    $("stress").requestSubmit();
  };
  $("stress").onsubmit = safe(async (e) => {
    e.preventDefault();
    if (!reviewerKey) {
      $("key-dialog").showModal();
      return;
    }
    $("apply").disabled = true;
    try {
      const body = {
        kind: $("shock").value,
        branch: $("stress-branch").value,
        sku: $("stress-sku").value,
        percent: Number($("percent").value),
      };
      const r = await api("/scenario", {
        method: "PUT",
        body: JSON.stringify(body),
      });
      await refreshEvidence(
        stressLabel(r.scenario) + " · earlier drafts invalidated.",
      );
    } finally {
      $("apply").disabled = false;
    }
  });
  $("interpret").onclick = safe(async () => {
    const goal = $("goal").value;
    $("interpret").disabled = true;
    $("suggestion").textContent = "Checking the local model…";
    try {
      const r = await api("/interpret", {
        method: "POST",
        body: JSON.stringify({ goal }),
      });
      if ($("goal").value !== goal) {
        $("suggestion").textContent = "Goal changed. Request new filters.";
        return;
      }
      const c = r.config;
      $("objective").value = c.objective;
      $("sku").value = c.sku || "";
      $("horizon").value = c.horizon;
      $("branch").value = c.branches.length === 1 ? c.branches[0] : "";
      $("suggestion").textContent =
        r.source +
        " · Check all four filters before investigating. Stress assumptions require Scenario lab.";
    } catch (err) {
      $("suggestion").textContent = err.message;
    } finally {
      $("interpret").disabled = false;
    }
  });
  $("goal").oninput = () => {
    if ($("suggestion").textContent) {
      for (const id of ["horizon", "branch", "sku", "objective"])
        $(id).value = "";
      $("suggestion").textContent = "";
    }
  };
});
