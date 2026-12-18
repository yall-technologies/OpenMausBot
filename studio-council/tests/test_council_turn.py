import unittest

from orchestrator.bot_route import COUNCILS, council_model, council_models
from orchestrator.cloud_seats import HANDS_MODEL, SEATS, hands_differs_from_chair
from orchestrator.council_turn import calls, execute, require_four_cloud_models
from orchestrator.proxy_http import MISSING_KEY, chat_completion, models_payload


class CouncilTurnTest(unittest.TestCase):
    def test_hands_model_is_not_the_chair(self):
        hands_differs_from_chair()
        self.assertNotEqual(HANDS_MODEL, SEATS["chair"])

    def test_thirteen_councils_are_council_models(self):
        self.assertEqual(len(COUNCILS), 13)
        self.assertIn("architect", COUNCILS)
        self.assertEqual(council_model("ceo"), "council-ceo")
        self.assertEqual(len(council_models()), 13)

    def test_a_turn_uses_four_cloud_models(self):
        planned = calls(False)
        self.assertEqual(len(planned), 8)
        self.assertEqual(len(calls(True)), 11)
        require_four_cloud_models(planned)
        with self.assertRaises(ValueError):
            require_four_cloud_models([{"stage": "4", "seat": "chair", "model": SEATS["chair"]}])

    def test_execute_calls_every_seat_and_returns_the_verdict(self):
        seen = []

        def complete(model, stage):
            seen.append((model, stage))
            return f"{model}:{stage}"

        verdict = execute(calls(False), complete)
        self.assertEqual(verdict, f"{SEATS['chair']}:4")
        self.assertEqual({model for model, _stage in seen if model != "qwen3-8b"}, set(SEATS.values()))

    def test_council_chat_refuses_to_invent_an_answer_without_a_key(self):
        status, body = chat_completion({"model": "council-ceo"}, key_present=False, complete=lambda *_: "nope")
        self.assertEqual(status, 503)
        self.assertEqual(body["error"], MISSING_KEY)

    def test_council_chat_with_a_key_returns_the_chairman_text(self):
        status, body = chat_completion(
            {"model": "council-ceo"},
            key_present=True,
            complete=lambda model, stage: f"{model}:{stage}",
        )
        self.assertEqual(status, 200)
        self.assertEqual(body["choices"][0]["message"]["content"], f"{SEATS['chair']}:4")

    def test_models_list_includes_every_council(self):
        ids = [row["id"] for row in models_payload()["data"]]
        for name in COUNCILS:
            self.assertIn(council_model(name), ids)


if __name__ == "__main__":
    unittest.main()
