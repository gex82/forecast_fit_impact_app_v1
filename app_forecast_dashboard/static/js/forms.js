async function fetchJson(url, options = {}) {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  return res.json();
}

async function refreshRequests() {
  const tableBody = document.querySelector("#request-table tbody");
  if (!tableBody) return;
  const data = await fetchJson("/api/data-requests");
  tableBody.innerHTML = "";
  data.forEach((row) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${row.requester || ""}</td>
      <td>${row.details || ""}</td>
      <td>${row.due_date || ""}</td>
      <td>${row.status || "open"}</td>
    `;
    tableBody.appendChild(tr);
  });
}

async function refreshAssumptions() {
  const tableBody = document.querySelector("#assumption-table tbody");
  if (!tableBody) return;
  const data = await fetchJson("/api/assumptions");
  tableBody.innerHTML = "";
  data.forEach((row) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${row.text || ""}</td>
      <td>${row.owner || ""}</td>
      <td>${row.review_date || ""}</td>
      <td>${row.scenario_id || ""}</td>
    `;
    tableBody.appendChild(tr);
  });
}

async function initGovernForms() {
  const requestForm = document.getElementById("request-form");
  if (requestForm) {
    requestForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const formData = new FormData(requestForm);
      const payload = Object.fromEntries(formData.entries());
      await fetchJson("/api/data-requests", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      requestForm.reset();
      refreshRequests();
    });
  }

  const assumptionForm = document.getElementById("assumption-form");
  if (assumptionForm) {
    assumptionForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const formData = new FormData(assumptionForm);
      const payload = {
        text: formData.get("text"),
        owner: formData.get("owner"),
        review_date: formData.get("review_date"),
        scenario_id: formData.get("scenario_id"),
        scenario_name: formData.get("scenario_name"),
        parameters: {
          demand_adjustment_pct: formData.get("demand_adjustment_pct"),
          cost_adjustment_pct: formData.get("cost_adjustment_pct"),
          lead_time_override_days: formData.get("lead_time_override_days"),
          service_level_target_pct: formData.get("service_level_target_pct"),
        },
      };
      await fetchJson("/api/assumptions", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      assumptionForm.reset();
      refreshAssumptions();
    });
  }

  document.querySelectorAll("button[data-scenario]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const scenarioId = btn.dataset.scenario;
      await fetchJson(`/api/scenarios/${scenarioId}/load`, { method: "POST" });
      window.location.reload();
    });
  });

  refreshRequests();
  refreshAssumptions();
}

window.initGovernForms = initGovernForms;
