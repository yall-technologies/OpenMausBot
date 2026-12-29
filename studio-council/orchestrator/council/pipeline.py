"""Run one council turn: each stage reads what the stage before it wrote."""

import json
from concurrent.futures import ThreadPoolExecutor

from orchestrator.council import stage_text
from orchestrator.council_call import take_reply
from orchestrator.council_turn import calls, require_four_cloud_models
from orchestrator.reply_gate import PHRASES, check as gate_check
from orchestrator.stage_rules import blind_packet, verdict

PEERS = {"A": ("B", "C"), "B": ("A", "C"), "C": ("A", "B")}
STAGE_NAMES = {"1": "three lenses drafting", "2": "blind stress-test", "3": "revision", "4": "chairman verdict"}


def _stage(planned: list[dict], stage: str) -> list[dict]:
    return [call for call in planned if call["stage"] == stage]


def _objections(seat: str, value: dict | None) -> list[dict]:
    if not value or not isinstance(value.get("objections"), list):
        return []
    found = []
    for item in value["objections"]:
        if isinstance(item, str):
            item = {"point": item}
        if not isinstance(item, dict):
            continue
        point = stage_text.as_text(item.get("point") or item.get("claim") or item.get("objection")).strip()
        if not point:
            continue
        label = str(item.get("target") or "").strip().upper()
        targets = [PEERS[seat]["XY".index(label)]] if label in ("X", "Y") else list(PEERS[seat])
        for target in targets:
            found.append({"seat": target, "from": seat, "point": point, "check": stage_text.as_text(item.get("check")), "refuted": False})
    return found


def _settle(seat: str, value: dict | None, objections: list[dict]) -> None:
    refuted = (value or {}).get("refuted") or []
    if not isinstance(refuted, list):
        return
    for item in refuted:
        if not isinstance(item, dict):
            continue
        point = stage_text.as_text(item.get("point")).strip().lower()
        evidence = stage_text.as_text(item.get("evidence")).strip()
        if not point or not evidence:
            continue
        for objection in objections:
            known = objection["point"].lower()
            if objection["seat"] == seat and (point in known or known in point):
                objection["refuted"] = True
                objection["evidence"] = evidence


class Turn:
    def __init__(self, council: str, messages: list[dict], grounding: dict, complete, *, record=None, progress=None):
        self.council = council
        self.messages = messages
        self.grounding = grounding
        self.complete = complete
        self.record = record or (lambda *_args: None)
        self.progress = progress or (lambda *_args: None)
        self.records: list[dict] = []

    def _ask(self, call: dict, material: str, note: str = "") -> dict:
        stage_prompt = stage_text.prompt(call, self.council, self.grounding["card"], material)
        if note:
            stage_prompt += "\n" + note
        sent = [*self.messages, {"role": "user", "content": stage_prompt}]
        raw = self.complete({**call, "messages": sent})
        last = [raw]

        def again(error: str) -> str:
            retry = [*sent, {"role": "assistant", "content": raw}, {"role": "user", "content": f"That reply was not valid: {error}. Reply with the JSON only."}]
            last.append(self.complete({**call, "messages": retry}))
            return stage_text.extract_json(last[-1])

        taken = take_reply(stage_text.extract_json(raw), stage_text.schema_for(call["stage"]), again)
        value = taken["value"]
        text = json.dumps(value, ensure_ascii=False) if value is not None else last[-1]
        return {"seat": call["seat"], "stage": call["stage"], "model": call["model"], "text": text, "value": value,
                "valid": taken["ok"], "tries": taken["asks"]}

    def _run(self, planned: list[dict], material_for) -> dict[str, dict]:
        stage = planned[0]["stage"]
        self.progress(stage, STAGE_NAMES[stage])
        with ThreadPoolExecutor(max_workers=len(planned)) as pool:
            done = list(pool.map(lambda call: self._ask(call, material_for(call["seat"])), planned))
        for row in done:
            self.records.append(row)
            self.record(row)
        return {row["seat"]: row for row in done}

    def run(self) -> dict:
        planned = calls(self.council, True)
        require_four_cloud_models(planned)
        ground = planned[0]
        packet = self.grounding["packet"]
        first = {"seat": ground["seat"], "stage": "0", "model": ground["model"], "text": packet, "value": None, "valid": True, "tries": 1}
        self.records.append(first)
        self.record(first)
        header = f"Grounding:\n{packet}"
        drafts = self._run(_stage(planned, "1"), lambda _seat: header)
        texts = {seat: stage_text.anonymous(row["text"]) for seat, row in drafts.items()}
        blind = blind_packet(texts)
        stress = self._run(_stage(planned, "2"), lambda seat: f"{header}\n\nDraft X:\n{blind[seat]['X']}\n\nDraft Y:\n{blind[seat]['Y']}")
        objections = [item for seat, row in stress.items() for item in _objections(seat, row["value"])]
        revised = dict(texts)
        if objections:
            def against(seat: str) -> str:
                named = "\n".join(f"- {item['point']} (check: {item['check'] or 'none named'})" for item in objections if item["seat"] == seat)
                return f"{header}\n\nYour draft:\n{texts[seat]}\n\nObjections against it:\n{named or 'none'}"
            rows = self._run(_stage(planned, "3"), against)
            for seat, row in rows.items():
                _settle(seat, row["value"], objections)
                if any(item["seat"] == seat for item in objections):
                    revised[seat] = stage_text.anonymous(row["text"])
        positions = {seat: _position(row) for seat, row in drafts.items()}
        later = {seat: _position_text(revised[seat]) for seat in revised}
        ruled = verdict(positions, dict(later), objections)
        kept = [stage_text.anonymous(point) for point in ruled["kept"]]
        material = [header]
        for seat in ruled["flagged"]:
            material.append(f"Lens {seat} changed its position without refuting an objection with evidence; weigh its first draft.")
        for seat in ("A", "B", "C"):
            material.append(f"Lens {seat} first draft:\n{texts[seat]}")
            if revised[seat] != texts[seat]:
                material.append(f"Lens {seat} revised draft:\n{revised[seat]}")
        for item in objections:
            state = "refuted" if item["refuted"] else "unrefuted"
            material.append(f"Objection to lens {item['seat']} ({state}): {stage_text.anonymous(item['point'])}")
        for seat, row in stress.items():
            ranking = (row["value"] or {}).get("ranking")
            if isinstance(ranking, list):
                order = [PEERS[seat]["XY".index(label)] for label in ranking if label in ("X", "Y")]
                if order:
                    material.append(f"Lens {seat} ranks: {', '.join(order)}")
        chair = _stage(planned, "4")
        body = "\n\n".join(material)
        final = self._run(chair, lambda _seat: body)["chair"]
        answer, gate = self._gated(chair[0], body, final)
        return {"answer": answer, "verdict": self.records[-1]["value"], "records": self.records, "gate": gate,
                "kept": kept, "positions": positions, "revised": later}

    def _judge(self, row: dict, answer: str, failures: int) -> dict:
        reasons = (row["value"] or {}).get("reasons") or []
        seen = "\n".join(message["content"] for message in self.messages).lower()
        known = [phrase for phrase in PHRASES if phrase.lower() in seen]
        matches = self.grounding["recall"] + known
        return gate_check(answer, self.grounding["ask"], [], failures, matches, "the grounding pack", cites=reasons)

    def _gated(self, chair: dict, body: str, final: dict) -> tuple[str, str]:
        answer = _answer(final)
        judged = self._judge(final, answer, 0)
        if judged["ok"]:
            return answer, "pass"
        reason = judged.get("reason", "refused")
        again = self._ask(chair, body, f"Your last answer failed the reply check ({reason}). Answer again in your own words, citing only what the material holds.")
        self.records.append({**again, "replaces": True})
        self.record(self.records[-1])
        answer = _answer(again)
        second = self._judge(again, answer, 1)
        return answer, "retry_pass" if second["ok"] else f"flagged:{second.get('reason', reason)}"


def _answer(row: dict) -> str:
    if row["value"] is not None:
        text = stage_text.render_verdict(row["value"])
        if text.strip():
            return text
    return row["text"]


def _position(row: dict) -> str:
    value = row["value"] or {}
    return stage_text.as_text(value.get("position")).strip() or row["text"]


def _position_text(text: str) -> str:
    try:
        value = json.loads(text)
    except json.JSONDecodeError:
        return text
    return stage_text.as_text(value.get("position")).strip() if isinstance(value, dict) and value.get("position") else text
