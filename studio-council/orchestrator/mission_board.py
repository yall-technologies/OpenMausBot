"""Assemble Mission Control panels from the tracker."""

import re

from orchestrator.company_view import colour
from orchestrator.db.mission_store import (
    answers, brakes, ideas, machines, positions, report_lines, routes, shots, steps, trials,
)

EIGHT = (
    "loading", "empty", "error", "no permission", "offline",
    "success", "first use", "too much content",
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
        "ideas": ideas(conn),
        "answers": answers(conn),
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
        f'<li>{row["model"]} {"up" if row["up"] else "down"} memory {row["memory_mb"]} queue {row["queue"]} '
        f'<button type="button">Turn on harness</button></li>'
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
    idea_rows = "".join(
        f'<li>{row["slug"]} {row["state"]} {row["forecast_date"] or "no forecast"} '
        f'mission fit {row["mission_fit"] or "unset"} '
        f'<button type="button">Local audit</button></li>'
        for row in data["ideas"]
    )
    parts.append(f'<section id="ideas"><h2>Ideas</h2><ul>{idea_rows}</ul></section>')
    parts.append('<section id="yes-card"><h2>Yes or no</h2>' + "".join(
        f'<p>{row["item_id"]} {row["answer"]}</p>' for row in data["answers"]
    ) + "</section>")
    reds = [row for row in data["company"] if row["colour"] == "red"]
    parts.append(_panel("wheel", "Company wheel", data["company"]))
    parts.append(_panel("department", "Department", data["company"]))
    parts.append(_panel("loops-board", "Loops board", data["company"]))
    parts.append(_panel("needs-you", "Needs you", reds))
    parts.append(_panel("cause", "Cause and effect", data["company"]))
    parts.append('<section id="stage"><h2>Stage</h2><button type="button">Open stage</button></section>')
    return with_states("".join(parts))


def _panel(section_id: str, title: str, rows: list[dict]) -> str:
    items = "".join(f'<li>{row["name"]} {row["colour"]} {row["signal"]}</li>' for row in rows)
    return (
        f'<section id="{section_id}"><h2>{title}</h2><ul>{items}</ul>'
        f'<button type="button">Open {title}</button></section>'
    )


def states_for(screen: str) -> list[dict]:
    return [{"screen": screen, "name": name} for name in EIGHT]


def with_states(html: str) -> str:
    sections = html.split("</section>")
    ids = re.findall(r'<section id="([^"]+)"', html)
    if len(ids) != len(sections) - 1:
        return html
    built = []
    for section_id, chunk in zip(ids, sections):
        items = "".join(f'<li data-state="{name}">{name}</li>' for name in EIGHT)
        built.append(chunk + f'<ol class="states" data-screen="{section_id}">{items}</ol></section>')
    return "".join(built) + sections[-1]
