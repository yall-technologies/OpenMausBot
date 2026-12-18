"""HTTP for vision triage, the manifest, accessibility proofs, and preview watches."""

from datetime import datetime
from pathlib import Path

from orchestrator.a11y_proof import attach, ready_to_verify
from orchestrator.audit_sweep import file_findings
from orchestrator.db.visual_store import attach_manifest, manifest_for
from orchestrator.personas import walk
from orchestrator.preview_watch import catch_journey, staged_outage
from orchestrator.vision_triage import axe_problems, fails_milestone, manifest, manifest_hash, review


def route_wave8(studio, method: str, path: str, body: dict):
    if method != "POST":
        return None
    if path == "/api/vision":
        result = review(body["shots"])
        filed = []
        if body.get("file"):
            rows = [row for row in result["findings"] if row["severity"] in {"Wrong", "Polish"}]
            filed = file_findings(studio, [{"shot": row["shot"], "severity": row["severity"], "screenshot": row["shot"]} for row in rows], body["now"])
        return 200, {**result, "fails": fails_milestone(result["findings"]), "items": filed}, "application/json"
    if path == "/api/axe":
        problems = axe_problems(body["report"])
        return 200, {"ok": not problems, "problems": problems}, "application/json"
    if path == "/api/visual-manifest":
        document = manifest(body["shots"], body["axe"], body["findings"])
        digest = manifest_hash(document)
        with studio.unit.transaction():
            attach_manifest(studio.unit.conn, body["commit"], body["pr"], digest, body["now"])
        stored = manifest_for(studio.unit.conn, body["pr"])
        return 200, {"hash": digest, "pr": stored["manifest_hash"], "pack": digest}, "application/json"
    if path == "/api/a11y":
        try:
            with studio.unit.transaction():
                names = attach(studio.unit.conn, body["item"], Path(body["folder"]))
        except ValueError as exc:
            return 400, {"error": str(exc)}, "application/json"
        return 200, {"checks": names, "verified": ready_to_verify(studio.unit.conn, body["item"])}, "application/json"
    if path == "/api/personas":
        return 200, {"reports": walk(body["journeys"])}, "application/json"
    if path == "/api/preview-journey":
        return 200, catch_journey(body["journeys"]), "application/json"
    if path == "/api/outage":
        row_id = staged_outage(studio, datetime.fromisoformat(body["down"]), datetime.fromisoformat(body["now"]))
        return 200, {"incident": row_id}, "application/json"
    if path == "/api/audit-sweep":
        return 200, {"items": file_findings(studio, body["findings"], body["now"])}, "application/json"
    if path == "/api/design-brief":
        from orchestrator.design_pack import brief
        return 200, brief(body["screens"], body["catalog"], body["findings"]), "application/json"
    return None
