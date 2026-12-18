"""Checklist triage for fixture shots. The local vision port is not opened."""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECKLIST = ROOT / "control" / "vision_checklist.md"
SECOND = ROOT / "control" / "vision_second.md"
SCHEMA = ROOT / "control" / "schemas" / "vision_finding.schema.json"
SEVERITY = {"Broken", "Wrong", "Polish", "OK"}
AXE_TAGS = {"wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"}


class Session:
    def __init__(self) -> None:
        self.loaded = False

    def load(self) -> None:
        self.loaded = True

    def unload(self) -> None:
        self.loaded = False


def checklist_lines() -> list[str]:
    return [line.strip() for line in CHECKLIST.read_text().splitlines() if line.strip() and not line.startswith("Look")]


def validate(finding: dict) -> None:
    schema = json.loads(SCHEMA.read_text())
    required = schema["required"]
    allowed = set(schema["properties"]["severity"]["enum"])
    if any(not isinstance(finding.get(key), str) or not finding.get(key) for key in required):
        raise ValueError("finding does not match the schema")
    if finding["severity"] not in allowed or allowed != SEVERITY:
        raise ValueError("finding does not match the schema")


def classify(shot: dict) -> dict:
    name = shot["name"]
    if shot.get("overlap") or shot.get("cutoff"):
        return {"shot": name, "severity": "Broken", "kind": "overlap", "note": checklist_lines()[0]}
    if shot.get("misaligned"):
        return {"shot": name, "severity": "Wrong", "kind": "align", "note": checklist_lines()[1]}
    if float(shot.get("contrast", 7)) < 4.5:
        return {"shot": name, "severity": "Wrong", "kind": "contrast", "note": checklist_lines()[2]}
    if shot.get("off_token"):
        return {"shot": name, "severity": "Polish", "kind": "token", "note": checklist_lines()[3]}
    if shot.get("empty") and not shot.get("next_action"):
        return {"shot": name, "severity": "Wrong", "kind": "empty", "note": checklist_lines()[4]}
    if shot.get("map_mismatch"):
        return {"shot": name, "severity": "Wrong", "kind": "map", "note": checklist_lines()[5]}
    return {"shot": name, "severity": "OK", "kind": "clear", "note": "no finding"}


def confirm(shot: dict, finding: dict) -> dict:
    second = SECOND.read_text().strip()
    if "Broken" not in second:
        raise ValueError("the second prompt is only for a Broken finding")
    if shot.get("confirm") is False:
        return {**finding, "severity": "OK", "note": "withdrawn", "confirmed": 0, "prompt": "second"}
    return {**finding, "confirmed": 1, "prompt": "second"}


def review(shots: list[dict]) -> dict:
    session = Session()
    session.load()
    findings = []
    prompts = []
    try:
        for shot in shots:
            finding = classify(shot)
            validate(finding)
            prompts.append("checklist")
            if finding["severity"] == "Broken":
                finding = confirm(shot, finding)
                validate({key: finding[key] for key in ("shot", "severity", "kind", "note")})
                prompts.append("second")
            findings.append(finding)
    finally:
        session.unload()
    return {"findings": findings, "prompts": prompts, "loaded": session.loaded}


def fails_milestone(findings: list[dict]) -> bool:
    return any(row["severity"] == "Broken" and row.get("confirmed") for row in findings)


def axe_problems(report: dict) -> list[str]:
    if not AXE_TAGS <= set(report.get("tags_run") or []):
        return ["axe tags missing"]
    return [row["id"] for row in report.get("violations") or []]


def manifest(shot_hashes: dict, axe: dict, findings: list[dict]) -> dict:
    return {"shots": shot_hashes, "axe": axe, "findings": findings}


def manifest_hash(document: dict) -> str:
    raw = json.dumps(document, sort_keys=True).encode()
    return hashlib.sha256(raw).hexdigest()
