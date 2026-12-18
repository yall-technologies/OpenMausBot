"""Store the nine lens rows and the chairman row from the council's own call plan."""

from orchestrator.council_turn import calls
from orchestrator.db.turn_stage_store import write_stage


def store(conn, council: str, turn_id: str, complete) -> dict:
    planned = calls(council, True)
    lenses = [call for call in planned if call["seat"] in {"A", "B", "C"}]
    chairs = [call for call in planned if call["seat"] == "chair"]
    if len(lenses) != 9 or len(chairs) != 1:
        raise ValueError("stage 1 stores nine lens rows and a chairman row")
    models = set()
    for call in lenses + chairs:
        text = complete(call)
        write_stage(conn, turn_id, int(call["stage"]), call["seat"], call["model"], text, "valid", None, 1)
        models.add(call["model"])
    if len(models) < 4:
        raise ValueError("the lens rows and the chairman come from four models")
    return {"lenses": len(lenses), "chairman": len(chairs), "models": models}
