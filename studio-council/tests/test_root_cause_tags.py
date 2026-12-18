"""B24: each root-cause test stops at the first cause it proves."""

import json
import tempfile
import unittest
from pathlib import Path

from orchestrator.root_cause import classify, unknown_share_triggers
from plants import NOW, connect, plant


def _once(directory: Path, ref: str, **kwargs):
    conn = connect(directory)
    plant(conn, directory, ref, **kwargs)
    result = classify(conn, ref, night=True, now=NOW)
    row = conn.execute("SELECT tag, method, evidence_json FROM root_causes WHERE failure_ref = ?", (ref,)).fetchone()
    return conn, result, row


class RootCauseTagTest(unittest.TestCase):
    def test_tool_stops_before_later_tests(self):
        with tempfile.TemporaryDirectory() as raw:
            conn, result, row = _once(Path(raw), "toolstop", text="broken tool", signature="timeout", skipped=True, with_check=False)
            self.assertEqual(result["tag"], "tool")
            self.assertEqual(result["tests_ran"], ["tool"])
            self.assertNotIn("process", result["results"])
            conn.close()

    def test_process_stops_before_unmeasured(self):
        with tempfile.TemporaryDirectory() as raw:
            conn, result, _row = _once(
                Path(raw), "procstop", text="skipped the gate step", signature="assertion failed", skipped=True,
            )
            self.assertEqual(result["tag"], "process")
            self.assertEqual(result["tests_ran"], ["tool", "process"])
            self.assertFalse(result["results"]["tool"])
            conn.close()

    def test_coverage_gap_is_process(self):
        with tempfile.TemporaryDirectory() as raw:
            conn, result, _row = _once(
                Path(raw), "covstop", text="coverage hole", signature="assertion failed", coverage=True,
            )
            self.assertEqual(result["tag"], "process")
            conn.close()

    def test_unmeasured_when_no_check(self):
        with tempfile.TemporaryDirectory() as raw:
            conn, result, _row = _once(
                Path(raw), "nocheck", text="item with no check", signature="assertion failed", with_check=False,
            )
            self.assertEqual(result["tag"], "unmeasured")
            self.assertNotIn("recall", result["results"])
            conn.close()

    def test_recall_sets_miss_and_stops(self):
        with tempfile.TemporaryDirectory() as raw:
            conn, result, row = _once(
                Path(raw), "recallme", text="hidden memory row was not returned", signature="assertion failed",
                memory="memrecall", pass_if="memory",
            )
            self.assertEqual(result["tag"], "recall")
            self.assertNotIn("spec", result["results"])
            evidence = json.loads(row["evidence_json"])
            self.assertEqual(len(evidence["replay_ids"]), 1)
            self.assertIn("added_memory", evidence["changed"])
            self.assertEqual(evidence["before"], "fail")
            self.assertEqual(evidence["after"], "pass")
            self.assertEqual(conn.execute("SELECT outcome FROM recall_log WHERE event_id = 'recallmeev'").fetchone()[0], "miss")
            conn.close()

    def test_spec_from_owner_wrong_and_from_missing_intent(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            conn = connect(directory)
            plant(conn, directory, "specown", text="built the wrong page", signature="", locked_pass=True, owner_wrong=True)
            plant(conn, directory, "specmiss", text="started without the audience", signature="assertion failed", intent_missing=["audience"])
            owned = classify(conn, "specown", night=True, now=NOW)
            missed = classify(conn, "specmiss", night=True, now=NOW)
            self.assertEqual(owned["tag"], "spec")
            self.assertEqual(missed["tag"], "spec")
            self.assertNotIn("prompt", owned["results"])
            self.assertNotIn("prompt", missed["results"])
            conn.close()

    def test_prompt_same_model_stops_before_model(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            conn, result, row = _once(
                directory, "vague", text="brief dropped the owners numbers", signature="assertion failed",
                pass_if="owner_words",
            )
            self.assertEqual(result["tag"], "prompt")
            self.assertNotIn("model", result["results"])
            evidence = json.loads(row["evidence_json"])
            self.assertEqual(evidence["changed"], "compiled_from=owner_words")
            brief = json.loads((directory / "vague" / "brief.json").read_text())
            self.assertEqual(brief["hands_model"], brief["original_model"])
            conn.close()

    def test_model_when_prompt_replay_fails(self):
        with tempfile.TemporaryDirectory() as raw:
            conn, result, row = _once(
                Path(raw), "othermodel", text="same brief other hands", signature="assertion failed",
                pass_if="other_model",
            )
            self.assertEqual(result["tag"], "model")
            self.assertFalse(result["results"]["prompt"])
            self.assertIn("hands_model=other-hands", json.loads(row["evidence_json"])["changed"])
            conn.close()

    def test_gap_is_written_once(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            conn = connect(directory)
            plant(conn, directory, "gaponce", text="never seen failure kind", signature="assertion failed", pass_if="none")
            first = classify(conn, "gaponce", night=True, now=NOW)
            self.assertEqual(first["tag"], "gap")
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM organizational_memory WHERE title = 'gap'").fetchone()[0], 1)
            plant(conn, directory, "gaptwo", text="never seen failure kind", signature="assertion failed", pass_if="none")
            second = classify(conn, "gaptwo", night=True, now=NOW)
            self.assertNotEqual(second["tag"], "gap")
            conn.close()

    def test_unknown_escalates_to_andy(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            conn = connect(directory)
            plant(
                conn, directory, "unknowns", text="nothing matches this", signature="assertion failed",
                memory="memunk", pass_if="none",
            )
            result = classify(conn, "unknowns", night=True, now=NOW)
            self.assertEqual(result["tag"], "unknown")
            self.assertEqual(result["tests_ran"][-1], "unknown")
            self.assertFalse(result["results"]["gap"])
            kind = conn.execute("SELECT kind FROM escalations").fetchone()[0]
            self.assertEqual(kind, "andy")
            conn.close()

    def test_unknown_above_one_in_ten_fires(self):
        with tempfile.TemporaryDirectory() as raw:
            conn = connect(Path(raw))
            self._seed(conn, unknown=10, other=90, when=NOW)
            self.assertFalse(unknown_share_triggers(conn, NOW))
            conn.execute(
                "UPDATE root_causes SET tag = 'unknown', method = 'andy' WHERE failure_ref = ?",
                (f"t-{NOW}-0",),
            )
            self.assertTrue(unknown_share_triggers(conn, NOW))
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM reaudit_triggers").fetchone()[0], 1)
            conn.close()
        with tempfile.TemporaryDirectory() as raw:
            conn = connect(Path(raw))
            self._seed(conn, unknown=11, other=89, when="2026-12-01 12:00:00")
            self.assertFalse(unknown_share_triggers(conn, NOW))
            conn.close()

    def _seed(self, conn, *, unknown: int, other: int, when: str) -> None:
        for index in range(unknown):
            self._cause(conn, f"u-{when}-{index}", "unknown", "andy", when)
        for index in range(other):
            self._cause(conn, f"t-{when}-{index}", "tool", "rule", when)

    def _cause(self, conn, ref: str, tag: str, method: str, when: str) -> None:
        conn.execute(
            "INSERT INTO root_causes (id, failure_kind, failure_ref, tag, method, evidence_json, created_at)"
            " VALUES (?, 'gate', ?, ?, ?, ?, ?)",
            (ref, ref, tag, method, '{"replay_ids":[],"changed":"seed","before":"seed","after":"seed"}', when),
        )


if __name__ == "__main__":
    unittest.main()
