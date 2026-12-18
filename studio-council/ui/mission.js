const alertBox = document.querySelector("#alert");
const paused = document.querySelector("#paused");
const statusBody = document.querySelector("#status");
const gates = document.querySelector("#gates");

function showError(text) {
  alertBox.hidden = false;
  alertBox.textContent = text;
}

async function readJson(response) {
  const payload = await response.json();
  if (!response.ok) throw new Error(payload.error || "The request failed");
  return payload;
}

function field(row, key) {
  const value = row[key];
  return value === null || value === undefined || value === "" ? "—" : String(value);
}

async function refresh() {
  const [health, status, gateRuns] = await Promise.all([
    fetch("/health").then(readJson),
    fetch("/api/status").then(readJson),
    fetch("/api/gate-runs").then(readJson),
  ]);
  paused.textContent = health.paused;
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

let pauseAsked = false;
document.querySelector("#pause").addEventListener("click", async () => {
  if (!pauseAsked) {
    pauseAsked = true;
    showError("Confirm pause");
    return;
  }
  try {
    await readJson(await fetch("/api/pause", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ confirm: true }),
    }));
    await refresh();
  } catch (error) {
    showError(error.message);
  }
});

refresh().catch((error) => showError(error.message));
setInterval(() => refresh().catch((error) => showError(error.message)), 1000);
