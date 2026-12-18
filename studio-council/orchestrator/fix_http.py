"""One job: loopback HTTP routes for proposals, evals, and distilled wins."""

import re
from pathlib import Path

from orchestrator.evals_run import EvalRefused, phoenix_url, run_suite
from orchestrator.improve import ProposalRefused, advance, distill_win, merge, propose
from orchestrator.improve_settle import settle


def try_post(handler, path: str) -> bool:
    routes = {
        "/v1/improvements": _propose,
        "/v1/evals/fast": lambda item: _suite(item, "fast"),
        "/v1/procedures": _distill,
    }
    if path in routes:
        result = routes[path](handler)
        if result is not None:
            handler._send(*result)
        return True
    match = re.fullmatch(r"/v1/improvements/([^/]+)/(advance|merge|settle)", path)
    if match:
        result = _act(handler, match.group(1), match.group(2))
        if result is not None:
            handler._send(*result)
        return True
    return False


def _root(handler) -> Path:
    return Path(handler.server.studio_root)


def _db(handler):
    from orchestrator.training_http import open_tracker
    return open_tracker(handler.server.db_path)


def _propose(handler) -> tuple[int, dict]:
    body = handler._body()
    if body is None:
        return None
    required = ("kind", "target_path", "new_text", "case_text", "case_id", "proposer", "source", "now")
    if any(not body.get(name) for name in required):
        return 400, {"error": "proposal is missing a field"}
    conn = _db(handler)
    try:
        result = propose(
            conn, root=_root(handler), now=body["now"], phoenix_url=body.get("phoenix_url") or phoenix_url(_root(handler)),
            kind=body["kind"], target_path=body["target_path"], new_text=body["new_text"], case_text=body["case_text"],
            case_id=body["case_id"], proposer=body["proposer"], source=body["source"],
            adds_step=int(body.get("adds_step") or 0), removal_considered=body.get("removal_considered"),
            parking_considered=body.get("parking_considered"), root_cause_id=body.get("root_cause_id"),
            complaint_id=body.get("complaint_id"),
        )
    except (ProposalRefused, EvalRefused) as error:
        return 409, {"error": str(error)}
    finally:
        conn.close()
    return 200, result


def _suite(handler, suite: str) -> tuple[int, dict]:
    body = handler._body() or {}
    conn = _db(handler)
    try:
        result = run_suite(
            conn, _root(handler), suite, now=str(body.get("now") or ""),
            phoenix_url=body.get("phoenix_url") or phoenix_url(_root(handler)), force=bool(body.get("force")),
        )
        conn.commit()
    except EvalRefused as error:
        return 409, {"error": str(error)}
    finally:
        conn.close()
    return 200 if result["exit"] == 0 else 422, result


def _act(handler, improvement_id: str, action: str):
    body = handler._body()
    if body is None:
        return None
    conn = _db(handler)
    try:
        if action == "advance":
            result = advance(conn, improvement_id, _root(handler), now=body["now"], phoenix_url=body.get("phoenix_url") or phoenix_url(_root(handler)))
        elif action == "merge":
            result = merge(conn, improvement_id, _root(handler), now=body["now"], reviewer=body["reviewer"], decision=body["decision"])
        else:
            result = settle(conn, improvement_id, _root(handler), now=body["now"])
    except (ProposalRefused, EvalRefused, KeyError) as error:
        return 409, {"error": str(error)}
    finally:
        conn.close()
    return 200, result


def _distill(handler) -> tuple[int, dict] | None:
    body = handler._body()
    if body is None:
        return None
    if not body.get("item_id"):
        return 400, {"error": "item_id is required"}
    conn = _db(handler)
    try:
        procedure_id = distill_win(conn, body["item_id"], now=str(body.get("now") or ""))
    finally:
        conn.close()
    if procedure_id is None:
        return 200, {"procedure_id": None}
    return 200, {"procedure_id": procedure_id}


def bind_root(server, root: Path) -> None:
    server.studio_root = Path(root)
