"""Assemble Mission Control panels from the tracker."""

from orchestrator.company_view import colour
from orchestrator.db.mission_store import (
    brakes, machines, positions, report_lines, routes, shots, steps, trials,
)


def board(studio, item_id: str | None = None) -> dict:
    conn = studio.unit.conn
    paused = studio.control.control("paused") or "0"
    pending = [row for row in studio.inbox.items() if row["status"] == "pending"]
    done = [row for row in studio.inbox.items() if row["status"] == "done"]
    lines = report_lines(conn)
    runs = studio.loops.runs()
    latest: dict[str, str] = {}
    for row in runs:
        latest[row["loop_id"]] = row["result"]
    incidents = [row for row in studio.loops.incidents() if not row.get("closed_at")]
    company = []
    for loop in studio.loop_rows:
        painted = colour(latest.get(loop["id"]), bool(incidents), False, False)
        company.append({"name": loop["id"], "colour": painted["colour"], "signal": painted["signal"]})
    return {
        "header": {"in_flight": len(pending), "paused": paused, "no_report": not lines},
        "steps": steps(conn, item_id) if item_id else [],
        "brakes": brakes(conn),
        "council": positions(conn),
        "gates": studio.control.gate_runs(),
        "proof": shots(conn),
        "scoreboard": {
            "done": len(done), "open": len(pending), "incidents": len(incidents),
            "red_loops": sum(1 for row in company if row["colour"] == "red"),
            "forecast": 0, "accuracy": 0,
        },
        "machine": machines(conn),
        "health": lines,
        "trials": trials(conn),
        "routing": routes(conn),
        "company": company,
    }


def fragment(data: dict) -> str:
    header = data["header"]
    parts = [
        f'<section id="header"><h2>Header</h2><p>{header["in_flight"]} in flight</p>'
        f'<p>{"NO REPORT" if header["no_report"] else "Report filed"}</p>'
        f'<button type="button" id="audit">Local audit</button></section>',
    ]
    step_rows = "".join(f'<li>step {row["step"]} {row["state"]}</li>' for row in data["steps"])
    parts.append(f'<section id="steps"><h2>Item circle</h2><ol>{step_rows}</ol></section>')
    brakes = data["brakes"]
    if brakes:
        parts.append(
            f'<section id="brakes"><h2>Brakes</h2><p>attempt {brakes["attempt"]}</p>'
            f'<p>plan {brakes["plan"]}</p><p>escalations {brakes["escalations"]}</p>'
            f'<p>minutes {brakes["minutes_left"]}</p></section>'
        )
    seats = "".join(
        f'<li>{row["model"]} {row["position"]} {"signed" if row["signed"] else "unsigned"}</li>'
        for row in data["council"]
    )
    parts.append(f'<section id="council"><h2>Council</h2><ul>{seats}</ul></section>')
    gate_rows = "".join(
        f'<li>{row["command"]} {"pass" if row["exit_code"] == 0 else "fail"} {row.get("output_path") or ""}</li>'
        for row in data["gates"]
    )
    parts.append(f'<section id="proof"><h2>Proof</h2>' + "".join(
        f'<p>{row["size"]} {row["finding"]}</p>' for row in data["proof"]
    ) + "</section>")
    score = data["scoreboard"]
    parts.append(
        '<section id="scoreboard"><h2>Scoreboard</h2>'
        f'<p>done {score["done"]}</p><p>open {score["open"]}</p><p>incidents {score["incidents"]}</p>'
        f'<p>red {score["red_loops"]}</p><p>forecast {score["forecast"]}</p><p>accuracy {score["accuracy"]}</p></section>'
    )
    parts.append('<section id="machine"><h2>Machine</h2><ul>' + "".join(
        f'<li>{row["model"]} {"up" if row["up"] else "down"} memory {row["memory_mb"]} queue {row["queue"]}</li>'
        for row in data["machine"]
    ) + "</ul></section>")
    parts.append('<section id="health"><h2>Health</h2><ul>' + "".join(
        f"<li>{line}</li>" for line in data["health"]
    ) + "</ul></section>")
    parts.append('<section id="trials"><h2>Trials</h2><ul>' + "".join(
        f"<li>{name}</li>" for name in data["trials"]
    ) + "</ul></section>")
    parts.append('<section id="routing"><h2>Routing</h2><ul>' + "".join(
        f'<li>{row["item_id"]} {row["pick"]}</li>' for row in data["routing"]
    ) + "</ul></section>")
    parts.append('<section id="company"><h2>Company</h2><ul>' + "".join(
        f'<li>{row["name"]} {row["colour"]} {row["signal"]}</li>' for row in data["company"]
    ) + "</ul></section>")
    parts.append(f'<section id="gates-live"><h2>Gates</h2><ul>{gate_rows}</ul></section>')
    return "".join(parts)
