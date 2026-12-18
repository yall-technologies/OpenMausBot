import unittest

from orchestrator.bot_route import COUNCILS, council_model, council_models
from orchestrator.cloud_seats import (
    HANDS_MODEL,
    SEAT_KEY_ENV,
    SEATS,
    hands_differs_from_chair,
    key_for_model,
    missing_seat_keys,
    url_for_model,
)
from orchestrator.council_turn import calls, execute, require_four_cloud_models
from orchestrator.proxy_http import MISSING_KEYS, chat_completion, models_payload


FULL_ENV = {env: f"key-{seat}" for seat, env in SEAT_KEY_ENV.items()}


class CouncilTurnTest(unittest.TestCase):
    def test_hands_model_is_not_the_chair(self):
        hands_differs_from_chair()
        self.assertNotEqual(HANDS_MODEL, SEATS["chair"])

    def test_each_seat_has_its_own_key_name(self):
        self.assertEqual(len(set(SEAT_KEY_ENV.values())), 4)
        self.assertEqual(missing_seat_keys({}), list(SEAT_KEY_ENV.values()))
        self.assertEqual(missing_seat_keys(FULL_ENV), [])
        self.assertNotEqual(key_for_model(SEATS["A"], FULL_ENV), key_for_model(SEATS["chair"], FULL_ENV))

    def test_a_seat_can_use_its_own_api_address(self):
        env = {"OLLAMA_URL_GLM": "https://glm.example/v1/chat/completions"}
        self.assertEqual(url_for_model(SEATS["B"], env), "https://glm.example/v1/chat/completions")
        self.assertTrue(url_for_model(SEATS["A"], env).startswith("https://ollama.com/"))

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

    def test_execute_keeps_one_record_per_call(self):
        def complete(call):
            return f"{call['seat']}:{call['stage']}"

        verdict, records = execute(calls(False), complete)
        self.assertEqual(verdict, "chair:4")
        self.assertEqual([row["seat"] for row in records], ["grounding", "A", "B", "C", "A", "B", "C", "chair"])
        self.assertEqual(len({row["model"] for row in records if row["seat"] != "grounding"}), 4)

    def test_one_shared_key_does_not_count_as_four_seat_keys(self):
        status, body = chat_completion(
            {"model": "council-ceo"},
            env={"OLLAMA_API_KEY": "shared"},
            complete=lambda *_: "nope",
        )
        self.assertEqual(status, 503)
        self.assertEqual(body["error"], MISSING_KEYS)
        self.assertEqual(len(body["missing"]), 4)

    def test_council_chat_returns_the_verdict_and_every_seat_record(self):
        def complete(call, _env, _hands):
            return f"{call['seat']}:{call['stage']}"

        status, body = chat_completion({"model": "council-ceo"}, env=FULL_ENV, complete=complete)
        self.assertEqual(status, 200)
        self.assertEqual(body["choices"][0]["message"]["content"], "chair:4")
        self.assertEqual(len(body["council_calls"]), 8)
        self.assertNotIn("key-A", str(body))

    def test_models_list_includes_every_council(self):
        ids = [row["id"] for row in models_payload()["data"]]
        for name in COUNCILS:
            self.assertIn(council_model(name), ids)


if __name__ == "__main__":
    unittest.main()
