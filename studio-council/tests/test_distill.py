"""Verified pairs are exported, and three examples appear only after fifty."""

import json
import tempfile
import unittest
from pathlib import Path

from plants import NOW, connect
from orchestrator.db import improve_io
from orchestrator.distill_export import DistillRefused, export, pairs
from orchestrator.examples import brief, serve

ROOT = Path(__file__).resolve().parents[1]


def _verified(conn, item: str, workspace: str, body: str, verdict: str | None, first_exit: int) -> None:
    conn.execute(
        "INSERT INTO workspaces (slug, title, summary, path, branch, created_at) VALUES (?, ?, 'w', ?, ?, ?)",
        (workspace, workspace, f"/tmp/{workspace}", f"branch-{workspace}", NOW),
    )
    conn.execute(
        "INSERT INTO milestones (id, workspace, seq, title) VALUES (?, ?, 1, ?)",
        (workspace + "ms", workspace, workspace),
    )
    conn.execute(
        "INSERT INTO step_runs (id, workspace, item_id, step, status, proof_ref, started_at)"
        " VALUES (?, ?, ?, 11, 'done', 'proof', ?)",
        (item + "step", workspace, item, NOW),
    )
    conn.execute(
        "INSERT INTO briefs (id, item_id, returned_ids, body, model, owner_words) VALUES (?, ?, '[]', ?, 'hands-a', ?)",
        (item + "brief", item, body, body),
    )
    conn.execute(
        "INSERT INTO events (id, workspace, milestone, kind, created_at) VALUES (?, ?, ?, 'gate', ?)",
        (item + "ev", workspace, workspace + "ms", NOW),
    )
    conn.execute(
        "INSERT INTO gate_runs (id, milestone, attempt, command, exit_code, output_path, created_at)"
        " VALUES (?, ?, 1, 'check', ?, 'out', ?)",
        (item + "gate", workspace + "ms", first_exit, NOW),
    )
    if verdict:
        conn.execute("INSERT INTO inbox_raw (message_id, text, created_at) VALUES (?, ?, ?)", (item + "msg", verdict, NOW))
        conn.execute(
            "INSERT INTO owner_verdicts (id, message_id, target_kind, target_id, verdict, source, words, created_at)"
            " VALUES (?, ?, 'item', ?, ?, 'one_word', ?, ?)",
            (item + "verd", item + "msg", item, verdict, verdict, NOW),
        )


class DistillTest(unittest.TestCase):
    def test_export_keeps_verified_pairs_and_examples_wait_for_fifty(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            conn = connect(directory)
            _verified(conn, "good", "goodws", "ship the gate", "right", 0)
            _verified(conn, "bad", "badws", "ship the gate", "wrong", 0)
            _verified(conn, "priv", "privws", "row from horsegpt_lockbox", "right", 0)
            conn.execute(
                "INSERT INTO root_causes (id, failure_kind, failure_ref, workspace, role, tag, method, evidence_json, created_at)"
                " VALUES ('cause1', 'gate', 'goodgate', 'goodws', 'engineering', 'tool', 'rule',"
                " '{\"replay_ids\":[],\"changed\":\"tool\",\"before\":\"fail\",\"after\":\"pass\"}', ?)",
                (NOW,),
            )
            kept = pairs(conn)
            self.assertEqual([row["item_id"] for row in kept], ["good"])
            self.assertEqual(kept[0]["verdict"], "right")
            self.assertEqual(kept[0]["cause_tags"], ["tool"])
            self.assertTrue(kept[0]["passed_first"])
            path = export(conn, directory / "out")
            body = path.read_text()
            self.assertNotIn("horsegpt_lockbox", body)
            self.assertNotIn("wrong", body)
            _verified(conn, "leak", "leakws", "token glpat-1234567890abcdefghij", "right", 0)
            with self.assertRaises(DistillRefused):
                export(conn, directory / "leaky")
            self.assertFalse((directory / "leaky" / "pairs.jsonl").exists())
            accepted = [{"text": f"ship the gate number {index}"} for index in range(47)]
            accepted.extend([
                {"text": "alpha beta gamma"},
                {"text": "alpha beta delta"},
                {"text": "alpha beta epsilon"},
            ])
            query = "alpha beta"
            self.assertEqual(brief(query, accepted[:10], with_score=2, without_score=1), query)
            shown = brief(query, accepted, with_score=8, without_score=5)
            self.assertIn("alpha beta gamma", shown)
            self.assertIn("alpha beta delta", shown)
            self.assertIn("alpha beta epsilon", shown)
            self.assertNotIn("number 0", shown)
            self.assertEqual(brief(query, accepted, with_score=4, without_score=5), query)
            with_id = improve_io.insert_run(conn, suite="fast", git_sha="with", passed=8, total=10, output_path="with", now=NOW)
            without_id = improve_io.insert_run(conn, suite="fast", git_sha="without", passed=5, total=10, output_path="without", now=NOW)
            stored = {row["git_sha"] for row in conn.execute("SELECT git_sha FROM eval_runs")}
            self.assertEqual(stored, {"with", "without"})
            self.assertTrue(with_id and without_id)
            with self.assertRaises(ValueError):
                serve("decide")
            from orchestrator.reflective import propose_for_role
            self.assertIsNone(propose_for_role(conn, directory, "engineering", NOW))
            self.assertFalse(hasattr(__import__("orchestrator.examples", fromlist=["examples"]), "train"))
            self.assertFalse(hasattr(__import__("orchestrator.examples", fromlist=["examples"]), "promote"))
            conn.close()


if __name__ == "__main__":
    unittest.main()
