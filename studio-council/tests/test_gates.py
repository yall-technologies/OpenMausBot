import json
import tempfile
import unittest
from pathlib import Path

from orchestrator.gates import typecheck

ROOT = Path(__file__).resolve().parents[1]


class GateTest(unittest.TestCase):
    def test_a_planted_type_error_keeps_one_signature(self):
        gates = json.loads((ROOT / "control" / "gates.json").read_text())
        self.assertEqual(gates[0]["id"], "typecheck")
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            (root / "bad.ts").write_text('const n: number = "no";\n')
            first = typecheck(root)
            second = typecheck(root)
            self.assertNotEqual(first["exit"], 0)
            self.assertEqual(first["signature"], second["signature"])
            self.assertTrue(first["signature"])
            (root / "bad.ts").unlink()
            self.assertEqual(typecheck(root)["exit"], 0)


if __name__ == "__main__":
    unittest.main()
