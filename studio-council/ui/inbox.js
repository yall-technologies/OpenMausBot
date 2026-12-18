const alertBox = document.querySelector("#alert");
const empty = document.querySelector("#empty");
const items = document.querySelector("#items");
const statusBody = document.querySelector("#status");
const gates = document.querySelector("#gates");

function showError(text) {
  alertBox.hidden = false;
  alertBox.textContent = text;
}

function clearError() {
  alertBox.hidden = true;
  alertBox.textContent = "";
}

async function readJson(response) {
  const payload = await response.json();
  if (!response.ok) {
    throw new Error(payload.error || "The request failed");
  }
  return payload;
}

function field(row, key) {
  const value = row[key];
  return value === null || value === undefined || value === "" ? "—" : String(value);
}

async function refresh() {
  const [inbox, status, gateRuns] = await Promise.all([
    fetch("/api/inbox").then(readJson),
    fetch("/api/status").then(readJson),
    fetch("/api/gate-runs").then(readJson),
  ]);
  items.replaceChildren();
  empty.hidden = inbox.length > 0;
  for (const row of inbox) {
    const li = document.createElement("li");
    li.className = "item";
    const title = document.createElement("p");
    title.textContent = row.text;
    const meta = document.createElement("p");
    meta.textContent = `${row.status} · ${field(row, "workspace")}`;
    li.append(title, meta);
    if (row.status !== "done") {
      const form = document.createElement("form");
      form.innerHTML = "<label>Proof<input name='proof_ref' required></label><label>Signed by<input name='proof_by' required></label><label>Worker<input name='worker' required></label><button type='submit'>Mark done</button>";
      form.addEventListener("submit", async (event) => {
        event.preventDefault();
        clearError();
        const data = Object.fromEntries(new FormData(form).entries());
        const response = await fetch(`/api/inbox/${row.id}/done`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(data),
        });
        try {
          await readJson(response);
          await refresh();
        } catch (error) {
          showError(error.message);
        }
      });
      li.append(form);
    }
    items.append(li);
  }
  statusBody.replaceChildren();
  for (const row of status) {
    const tr = document.createElement("tr");
    for (const key of ["workspace", "milestone", "state", "last_proof", "next_step", "forecast_date"]) {
      const cell = document.createElement("td");
      cell.textContent = field(row, key);
      tr.append(cell);
    }
    statusBody.append(tr);
  }
  gates.replaceChildren();
  if (gateRuns.length === 0) {
    const li = document.createElement("li");
    li.textContent = "No gate runs yet.";
    gates.append(li);
  }
  for (const row of gateRuns) {
    const li = document.createElement("li");
    li.textContent = `${row.command} (${row.exit_code})`;
    gates.append(li);
  }
}

document.querySelector("#file").addEventListener("submit", async (event) => {
  event.preventDefault();
  clearError();
  const form = new FormData(event.target);
  const response = await fetch("/api/messages", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      message_id: crypto.randomUUID(),
      thread_id: form.get("thread"),
      author: form.get("author"),
      source: "thread",
      body: form.get("body"),
    }),
  });
  try {
    await readJson(response);
    event.target.reset();
    document.querySelector("#author").value = "owner";
    document.querySelector("#thread").value = "growth";
    await refresh();
  } catch (error) {
    showError(error.message);
  }
});

refresh().catch((error) => showError(error.message));
setInterval(() => refresh().catch((error) => showError(error.message)), 1000);
