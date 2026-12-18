"""Compile briefs inside one transaction, jailed to the studio work root."""

from pathlib import Path

from orchestrator.brief_check import BriefError
from orchestrator.brief_compiler import compile_brief
from orchestrator.db.tx import transaction


def jail_new(work_root: Path, raw: str) -> Path:
    root = work_root.resolve()
    candidate = Path(raw)
    path = candidate.resolve() if candidate.is_absolute() else (root / candidate).resolve()
    if path != root and root not in path.parents:
        raise PermissionError("path is outside the studio root")
    return path


def jail(work_root: Path, raw: str) -> Path:
    root = work_root.resolve()
    candidate = Path(raw)
    path = candidate.resolve() if candidate.is_absolute() else (root / candidate).resolve()
    if path != root and root not in path.parents:
        raise PermissionError("worktree is outside the studio root")
    if not path.exists():
        raise BriefError(f"missing worktree {path}")
    return path


def compile_many(conn, work_root: Path, payload: dict) -> list[dict]:
    owner = str(payload.get("owner_text") or "").strip()
    milestone = str(payload.get("milestone") or "").strip()
    if not owner or not milestone:
        raise BriefError("owner_text and milestone are required")
    briefs = payload.get("briefs")
    if not isinstance(briefs, list) or not briefs:
        raise BriefError("briefs are required")
    worktree = jail(work_root, str(payload.get("worktree") or work_root))
    results = []
    texts: list[str] = []
    with transaction(conn):
        for brief in briefs:
            if not isinstance(brief, dict):
                raise BriefError("brief shape")
            compiled = compile_brief(
                brief,
                owner_text=owner,
                worktree=worktree,
                milestone=milestone,
                conn=conn,
                siblings=texts,
                situation=str(payload.get("situation") or ""),
                recall_ids=list(payload.get("recall_ids") or []),
                ledger_rows=list(payload.get("ledger_rows") or []),
                pack=payload.get("pack"),
                model=payload.get("model"),
                notes=payload.get("model_notes") or {},
            )
            texts.append(compiled["text"])
            results.append({
                "id": compiled["id"],
                "role": compiled["role"],
                "hash": compiled["hash"],
                "path": str(compiled["path"]),
            })
    return results
