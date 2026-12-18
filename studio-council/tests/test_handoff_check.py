import unittest

from orchestrator.handoff_check import check_keys, send_handoff


class HandoffCheckTest(unittest.TestCase):
    def test_a_long_handoff_arrives_whole_and_swapped_keys_trip(self):
        body = "h" * 9000
        store = {}

        def write(record):
            store.clear()
            store.update(record)

        arrived = send_handoff(body, write=write, read_back=lambda: dict(store), limit=8000)
        self.assertTrue(arrived["sent"])
        self.assertTrue(arrived["as_file"])
        self.assertEqual(store["body"], body)
        self.assertEqual(store["length"], 9000)

        short = send_handoff("ready", write=write, read_back=lambda: dict(store), limit=8000)
        self.assertTrue(short["sent"])
        self.assertFalse(short["as_file"])

        def truncated():
            return {"body": "h" * 100, "sha256": "cut", "length": 100}

        failed = send_handoff(body, write=write, read_back=truncated, limit=8000)
        self.assertFalse(failed["sent"])
        self.assertEqual(failed["retry"], "file")
        keys = [{"id": "a", "label": "deepseek"}, {"id": "b", "label": "kimi"}]
        answers = {"a": "kimi", "b": "deepseek"}
        tripped = check_keys(keys, lambda key_id: answers[key_id])
        self.assertEqual(tripped["ids"], ["a", "b"])
        clear = check_keys(keys, lambda key_id: keys[0]["label"] if key_id == "a" else keys[1]["label"])
        self.assertFalse(clear["tripped"])


if __name__ == "__main__":
    unittest.main()
