"""Compile one brief: check it, render it, store the hash."""

import hashlib
import json
from pathlib import Path

from orchestrator.brief_check import BriefError, check_brief
from orchestrator.brief_roles import BP3, RACE_LINES, template_name
from orchestrator.brief_text import render_brief, similarity
from orchestrator.code_pack import pack_text
from orchestrator.model_probe import apply_notes
from orchestrator.db.briefs_io import briefs_for, insert_brief
from orchestrator.paths import ROOT

SCHEMAS = ROOT / "control" / "schemas"
TEMPLATES = ROOT / "control" / "brief_templates"
STOP_MARKERS = ("stop", "cap", "ask the owner", "dollar cap")


def strip_unsourced(text: str, ledger_quotes: list[str]) -> str:
    kept = []
    joined = "\n".join(ledger_quotes).lower()
    for line in text.splitlines():
        lowered = line.lower()
        if any(marker in lowered for marker in STOP_MARKERS) and lowered not in joined and not any(quote and quote.lower() in lowered for quote in ledger_quotes):
            continue
        kept.append(line)
    return "\n".join(kept)


def owner_card(ledger_rows: list[dict]) -> str:
    lines = ["## Owner card"]
    for row in ledger_rows:
        lines.append(f"- {row.get('id', '')}: {row.get('quote', '')}")
    return "\n".join(lines)


def split_by_size(briefs: list[dict], limit: int = 2) -> list[list[dict]]:
    """One reply carries at most `limit` briefs; the rest wait for later turns."""
    return [briefs[i:i + limit] for i in range(0, len(briefs), limit)] or [[]]


def compile_brief(
    brief: dict,
    *,
    owner_text: str,
    worktree: Path,
    milestone: str,
    conn,
    siblings: list[str] | None = None,
    situation: str = "",
    recall_ids: list[str] | None = None,
    ledger_rows: list[dict] | None = None,
    pack: dict | None = None,
    model: str | None = None,
    notes: dict | None = None,
    created_at: str = "2026-12-18T00:00:00Z",
) -> dict:
    check_brief(brief, owner_text, worktree, SCHEMAS)
    template = TEMPLATES / f"{template_name(brief['role'])}.md"
    if not template.is_file():
        raise BriefError(f"missing template {template.name}")
    rendered = render_brief(
        brief,
        template.read_text(),
        situation=situation,
        recall="\n".join(recall_ids or []),
        owner_card=owner_card(ledger_rows or []),
    )
    if brief["role"] == "ceo":
        rendered += BP3 + "\nChain: " + (brief.get("chain") or "this item moves the named number") + "\n"
    if pack:
        rendered += "\n" + pack_text(pack) + "\n"
    if model and notes and model in notes:
        rendered = apply_notes(rendered, notes[model], str(brief.get("constraints", "")))
    rendered = strip_unsourced(rendered, [row.get("quote", "") for row in (ledger_rows or [])])
    for other in siblings or []:
        if similarity(rendered, other) > 0.80:
            raise BriefError("briefs too similar")
    for line in RACE_LINES:
        if line not in rendered:
            raise BriefError("race line missing")
    digest = hashlib.sha256(rendered.encode()).hexdigest()
    folder = worktree / "_studio" / "briefs"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{milestone}-{template_name(brief['role'])}.md"
    path.write_text(rendered)
    memory_ids = json.dumps(recall_ids or [])
    row_id = insert_brief(conn, milestone, brief["role"], rendered, digest, memory_ids, created_at)
    return {"id": row_id, "path": path, "hash": digest, "text": rendered, "role": brief["role"]}


def handoff_ok(sent: str, read_back: str) -> bool:
    return len(sent) == len(read_back) and hashlib.sha256(sent.encode()).digest() == hashlib.sha256(read_back.encode()).digest()


def stored_hashes(conn, milestone: str) -> list[str]:
    return [row[2] for row in briefs_for(conn, milestone)]
