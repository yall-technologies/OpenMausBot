const briefForm = document.querySelector("#brief-form");
const brakeForm = document.querySelector("#brake-form");
const packetForm = document.querySelector("#packet-form");
const forecastForm = document.querySelector("#forecast-form");

function lines(value) {
  return value.split("\n").map((line) => line.trim()).filter(Boolean);
}

function show(id, text) {
  const node = document.querySelector(id);
  node.hidden = false;
  node.textContent = text;
}

function fail(errorId, statusId, message, emptyText) {
  const error = document.querySelector(errorId);
  error.hidden = false;
  error.textContent = message;
  document.querySelector(statusId).textContent = emptyText;
}

async function post(url, payload) {
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const body = await response.json();
  if (!response.ok) throw new Error(body.error || "request failed");
  return body;
}

async function loadBoard() {
  const [mission, team] = await Promise.all([
    fetch("/v1/mission").then((response) => response.json()),
    fetch("/v1/team").then((response) => response.json()),
  ]);
  const flight = document.querySelector("#flight");
  const ideaCount = mission.ideas.length;
  flight.textContent = mission.paused
    ? `Paused. ${ideaCount} ideas.`
    : `${ideaCount} ideas in flight.`;
  const ideas = document.querySelector("#ideas");
  ideas.replaceChildren();
  if (!mission.ideas.length) {
    ideas.textContent = "No ideas yet.";
  } else {
    for (const idea of mission.ideas) {
      const row = document.createElement("p");
      row.textContent = `${idea.title} (${idea.slug}) is ${idea.state}.`;
      ideas.append(row);
    }
  }
  const brakes = document.querySelector("#brakes");
  brakes.replaceChildren();
  if (!mission.brakes.length) {
    brakes.textContent = "No brake row yet.";
  } else {
    for (const brake of mission.brakes) {
      const row = document.createElement("p");
      row.textContent = `${brake.milestone}: plan ${brake.plan}, attempt ${brake.attempt}, escalations ${brake.escalations}.`;
      brakes.append(row);
    }
  }
  const council = document.querySelector("#council");
  council.replaceChildren();
  for (const bot of team.bots) {
    const row = document.createElement("p");
    row.textContent = `${bot.name}: ${bot.title}. ${bot.model}.`;
    council.append(row);
  }
}

briefForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  document.querySelector("#brief-error").hidden = true;
  try {
    const acceptance = lines(document.querySelector("#acceptance").value);
    const body = await post("/v1/briefs", {
      owner_text: document.querySelector("#owner").value,
      milestone: document.querySelector("#milestone").value || "m1",
      worktree: "demo",
      briefs: [{
        role: document.querySelector("#role").value.trim(),
        goal: document.querySelector("#goal").value.trim(),
        why: document.querySelector("#why").value.trim(),
        context: lines(document.querySelector("#context").value),
        constraints: document.querySelector("#constraints").value.trim(),
        out_of_scope: document.querySelector("#out").value.trim(),
        output_format: document.querySelector("#format").value.trim(),
        acceptance,
        questions: [{
          text: document.querySelector("#question").value.trim(),
          ask_whom: document.querySelector("#whom").value.trim(),
          default: "use the stated default",
        }],
        expert_frame: document.querySelector("#expert").value.trim(),
      }],
    });
    const row = body.briefs[0];
    show("#brief-result", `Stored ${row.role} brief ${row.hash.slice(0, 12)}.`);
    document.querySelector("#brief-error").hidden = true;
  } catch (err) {
    fail("#brief-error", "#brief-result", err.message, "Not stored.");
  }
});

brakeForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  document.querySelector("#brake-error").hidden = true;
  try {
    const body = await post("/v1/brakes", {
      milestone: document.querySelector("#milestone").value,
      workspace: document.querySelector("#workspace").value,
      signature: document.querySelector("#signature").value,
      has_plan_b: true,
    });
    const lead = body.heal_brief && body.heal_brief.length ? ` Next: ${body.heal_brief[0]}.` : "";
    show("#brake-result", `Plan ${body.plan}, attempt ${body.attempt}, ${body.action}.${lead}`);
    await loadBoard();
  } catch (err) {
    fail("#brake-error", "#brake-result", err.message, "No gate result yet.");
  }
});

document.querySelector("#pause").addEventListener("click", async () => {
  try {
    const body = await post("/v1/pause", {});
    show("#brake-result", body.claimed.length ? "Still claiming work." : "Paused. Claims nothing.");
    await loadBoard();
  } catch (err) {
    fail("#brake-error", "#brake-result", err.message, "No gate result yet.");
  }
});

packetForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  document.querySelector("#packet-error").hidden = true;
  try {
    const body = await post("/v1/andy/packet", {
      owner_text: document.querySelector("#owner").value,
      workspace: document.querySelector("#packet-workspace").value.trim(),
    });
    show("#packet-result", `Source material. Workspace ${body.workspace.slug}. ${body.lessons.length} lessons. Roles ${body.roles.join(", ")}.`);
  } catch (err) {
    fail("#packet-error", "#packet-result", err.message, "No packet yet.");
  }
});

document.querySelector("#reply-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  document.querySelector("#reply-error").hidden = true;
  try {
    const body = await post("/v1/replies", {
      role: document.querySelector("#reply-role").value.trim(),
      reply: {
        used_memory: lines(document.querySelector("#reply-memory").value),
        cites: lines(document.querySelector("#reply-cites").value),
        refs: lines(document.querySelector("#reply-refs").value),
        position: document.querySelector("#reply-position").value.trim(),
        evidence: [{ source: document.querySelector("#reply-source").value.trim() }],
        strongest_objection: document.querySelector("#reply-objection").value.trim(),
        would_change_my_mind: document.querySelector("#reply-mind").value.trim(),
      },
    });
    show("#reply-result", `Stored reply ${body.id}.`);
  } catch (err) {
    fail("#reply-error", "#reply-result", err.message, "No reply yet.");
  }
});

document.querySelector("#recall-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  document.querySelector("#recall-error").hidden = true;
  try {
    const body = await post("/v1/recall", {
      question: document.querySelector("#recall-q").value.trim(),
      workspace: document.querySelector("#recall-workspace").value.trim(),
    });
    const lines = body.results.map((row) => row.title);
    show("#recall-result", lines.length ? lines.join("; ") : "No matching rows.");
  } catch (err) {
    fail("#recall-error", "#recall-result", err.message, "No recall yet.");
  }
});

forecastForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  document.querySelector("#forecast-error").hidden = true;
  try {
    const tasks = JSON.parse(document.querySelector("#tasks").value);
    const body = await post("/v1/plans/simulate", { tasks, seed: 0, lanes: 1, runs: 1000 });
    show("#forecast-result", `P50 ${body.p50.toFixed(1)} minutes. Critical path ${body.critical_path.join(" → ")}.`);
  } catch (err) {
    fail("#forecast-error", "#forecast-result", err.message, "No forecast yet.");
  }
});

loadBoard().catch((err) => {
  document.querySelector("#flight").textContent = err.message;
});
