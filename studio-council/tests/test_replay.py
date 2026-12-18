"""Replay rules: one change, throwaway worktree, night queue, cap of three."""

import json
import tempfile
import unittest
from pathlib import Path

from orchestrator.replay import ReplayQueued, ReplayRefused, fingerprint, run
from orchestrator.root_cause import classify
from plants import NOW, connect, plant


class ReplayTest(unittest.TestCase):
    def test_one_change_leaves_the_real_worktree(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            conn = connect(directory)
            tree = plant(conn, directory, "onecase", text="one change", signature="assertion failed", pass_if="owner_words")
            before = fingerprint(tree)
            done = run(conn, "onecase", tree, {"compiled_from": "owner_words"}, night=True, local_audit=False, now=NOW)
            self.assertEqual(done["changed"], "compiled_from=owner_words")
            self.assertEqual(done["before"], "fail")
            self.assertEqual(done["after"], "pass")
            self.assertNotEqual(done["id"], "")
            self.assertEqual(fingerprint(tree), before)
            self.assertFalse(list(directory.glob(".replay-*")))
            with self.assertRaises(ReplayRefused):
                run(conn, "onecase", tree, {"compiled_from": "owner_words", "hands_model": "other-hands"}, night=True, local_audit=False, now=NOW)
            self.assertEqual(fingerprint(tree), before)
            conn.close()

    def test_replay_waits_unless_night_or_local_audit(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            conn = connect(directory)
            tree = plant(
                conn, directory, "waitcase", text="hidden memory row was not returned",
                signature="assertion failed", memory="memwait", pass_if="memory",
            )
            before = fingerprint(tree)
            waiting = classify(conn, "waitcase", night=False, local_audit=False, now=NOW)
            self.assertIsNone(waiting["tag"])
            self.assertTrue(waiting["queued"])
            self.assertNotIn("spec", waiting["tests_ran"])
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM replays").fetchone()[0], 0)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM replay_queue").fetchone()[0], 1)
            self.assertEqual(fingerprint(tree), before)
            plant(
                conn, directory, "auditcase", text="hidden memory row was not returned",
                signature="assertion failed", memory="memaudit", pass_if="memory",
            )
            audited = classify(conn, "auditcase", night=False, local_audit=True, now=NOW)
            self.assertEqual(audited["tag"], "recall")
            self.assertEqual(fingerprint(tree), before)
            conn.close()

    def test_evidence_from_a_replay_has_three_parts(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            conn = connect(directory)
            plant(conn, directory, "evcase", text="brief dropped the owners numbers", signature="assertion failed", pass_if="owner_words")
            classify(conn, "evcase", night=True, now=NOW)
            evidence = json.loads(conn.execute("SELECT evidence_json FROM root_causes").fetchone()[0])
            self.assertEqual(len(evidence["replay_ids"]), 1)
            self.assertEqual(evidence["changed"], "compiled_from=owner_words")
            self.assertEqual(evidence["before"], "fail")
            self.assertEqual(evidence["after"], "pass")
            conn.close()


if __name__ == "__main__":
    unittest.main()
