const briefForm = document.querySelector("#brief-form");
const brakeForm = document.querySelector("#brake-form");

function show(id, text, isError) {
  const node = document.querySelector(id);
  node.hidden = false;
  node.textContent = text;
  if (!isError) {
    const alert = document.querySelector(id.replace("result", "error"));
    if (alert) alert.hidden = true;
  }
}

async function post(url, payload) {
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const body = await response.json();
  if (!response.ok) {
    throw new Error(body.error || "request failed");
  }
  return body;
}

function engineeringBrief(owner, goal) {
  return {
    owner_text: owner,
    milestone: "m1",
    worktree: "demo",
    briefs: [{
      role: "engineering",
      goal: goal,
      why: "Barn managers run out of feed because nobody sees stock falling.",
      context: ["web/app/(app)/barn/", "web/components/barn/"],
      constraints: "No new login. No new table if inventory_items fits. Files stay at or under 300 lines.",
      out_of_scope: "Sending SMS this milestone. Pricing. Visual restyle.",
      output_format: "work_order.schema.json",
      acceptance: [
        "A barn member adds an item and sees it listed.",
        "Stock below the reorder level creates one notification row, not two.",
        "A member of another barn gets zero rows from the supplies query.",
      ],
      questions: [{
        text: "Does inventory_items already carry a reorder level column?",
        ask_whom: "council:architect",
        default: "add reorder_level numeric",
      }],
      expert_frame: "A senior full-stack engineer checks data ownership and the security rule before any screen.",
    }],
  };
}

briefForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const error = document.querySelector("#brief-error");
  error.hidden = true;
  briefForm.setAttribute("aria-busy", "true");
  try {
    const owner = document.querySelector("#owner").value;
    const goal = document.querySelector("#goal").value;
    const body = await post("/v1/briefs", engineeringBrief(owner, goal));
    const row = body.briefs[0];
    show("#brief-result", `Stored ${row.role} brief ${row.hash.slice(0, 12)}.`, false);
  } catch (err) {
    error.hidden = false;
    error.textContent = err.message;
    document.querySelector("#brief-result").textContent = "Not stored.";
  } finally {
    briefForm.removeAttribute("aria-busy");
  }
});

brakeForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const error = document.querySelector("#brake-error");
  error.hidden = true;
  try {
    const body = await post("/v1/brakes", {
      milestone: "m1",
      workspace: "barn",
      signature: document.querySelector("#signature").value,
      has_plan_b: true,
    });
    const lead = body.heal_brief && body.heal_brief.length ? ` Next: ${body.heal_brief[0]}.` : "";
    show("#brake-result", `Plan ${body.plan}, attempt ${body.attempt}, ${body.action}.${lead}`, false);
  } catch (err) {
    error.hidden = false;
    error.textContent = err.message;
  }
});

document.querySelector("#pause").addEventListener("click", async () => {
  const error = document.querySelector("#brake-error");
  try {
    const body = await post("/v1/pause", {});
    show("#brake-result", body.claimed.length ? "Still claiming work." : "Paused. Claims nothing.", false);
  } catch (err) {
    error.hidden = false;
    error.textContent = err.message;
  }
});

document.querySelector("#packet").addEventListener("click", async () => {
  const error = document.querySelector("#packet-error");
  error.hidden = true;
  try {
    const body = await post("/v1/andy/packet", {
      owner_text: document.querySelector("#owner").value,
      workspace: "barn",
    });
    const roles = body.roles.join(", ");
    show("#packet-result", `Source material. Workspace ${body.workspace.slug}. ${body.lessons.length} lessons. Roles ${roles}.`, false);
  } catch (err) {
    error.hidden = false;
    error.textContent = err.message;
    document.querySelector("#packet-result").textContent = "No packet yet.";
  }
});

document.querySelector("#forecast").addEventListener("click", async () => {
  const error = document.querySelector("#forecast-error");
  error.hidden = true;
  const tasks = [
    { id: "A", p50: 10, p90: 20, deps: [] },
    { id: "B", p50: 10, p90: 20, deps: ["A"] },
    { id: "C", p50: 10, p90: 20, deps: ["B"] },
    { id: "D", p50: 5, p90: 8, deps: [] },
    { id: "E", p50: 5, p90: 8, deps: ["D"] },
    { id: "F", p50: 30, p90: 50, deps: ["C"] },
  ];
  try {
    const body = await post("/v1/plans/simulate", { tasks, seed: 0, lanes: 1, runs: 1000, workspace: "barn" });
    show("#forecast-result", `P50 ${body.p50.toFixed(1)} minutes. Critical path ${body.critical_path.join(" → ")}.`, false);
  } catch (err) {
    error.hidden = false;
    error.textContent = err.message;
  }
});
