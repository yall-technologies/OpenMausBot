"""Andy's packet has four parts, and a thin intent is refused."""

import unittest

from tests.live_http import Running

OWNER = (
    "I want a barn supply tracker so people stop running out of feed. "
    "Low stock should text them. Make it look sharp."
)


class AndyTest(unittest.TestCase):
    def setUp(self):
        self.api = Running()

    def tearDown(self):
        self.api.close()

    def test_packet_has_source_workspace_lessons_and_roles(self):
        status, body = self.api.post("/v1/andy/packet", {"owner_text": OWNER, "workspace": "barn"})
        self.assertEqual(status, 200, body)
        self.assertEqual(body["owner_text"]["mark"], "source material")
        self.assertEqual(body["owner_text"]["text"], OWNER)
        self.assertEqual(body["workspace"]["slug"], "barn")
        self.assertEqual(len(body["lessons"]), 5)
        titles = [item["title"] for item in body["lessons"]]
        self.assertNotIn("Old note", titles)
        self.assertEqual(sorted(body["roles"]), ["engineering", "growth"])
        status, missing = self.api.post("/v1/andy/packet", {"owner_text": "", "workspace": "barn"})
        self.assertEqual(status, 422)

    def test_intent_stores_two_readings_and_refuses_one_word(self):
        status, body = self.api.post("/v1/intent", {"text": OWNER, "inbox_id": "in-1"})
        self.assertEqual(status, 200, body)
        self.assertGreaterEqual(len(body["other_readings"]), 2)
        self.assertTrue(body["missing"])
        self.assertTrue(body["missing"][0]["default"])
        row = self.api.httpd.app["conn"].execute("SELECT inbox_id FROM intents WHERE id = ?", (body["id"],)).fetchone()
        self.assertEqual(row["inbox_id"], "in-1")
        status, bad = self.api.post("/v1/intent", {"text": "hello", "inbox_id": "in-2"})
        self.assertEqual(status, 422)
        self.assertIn("other_readings", bad["error"])


if __name__ == "__main__":
    unittest.main()
