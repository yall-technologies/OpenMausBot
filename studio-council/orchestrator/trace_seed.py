"""Load every numbered row of Part 5 into the ledger. The quote is the row itself."""

from orchestrator.db.list_ledger import topic_exists
from orchestrator.ledger_writer import add


def part_rows(text: str) -> list[dict]:
    start = text.index("# PART 5")
    body = []
    for line in text[start:].splitlines()[1:]:
        if line.startswith("# ") and not line.startswith("##"):
            break
        body.append(line)
    rows = []
    for line in body:
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) < 4 or not cells[0].isdigit():
            continue
        rows.append({"number": int(cells[0]), "words": cells[1], "where": cells[2], "status": cells[3]})
    if not rows:
        raise ValueError("Part 5 has no numbered rows")
    return rows


def seed(conn, text: str, said_at: str) -> int:
    made = 0
    for row in part_rows(text):
        topic = f"trace.{row['number']}"
        if topic_exists(conn, topic):
            continue
        add(conn, topic, row["words"], row["words"], row["words"], "fact", said_at)
        made += 1
    return made
