import json
import unittest

from orchestrator.bot_route import COUNCILS, council_model, council_models
from orchestrator.cloud_seats import KEY_ENV, MODELS, chair_model, hands_model, missing_model_keys, url_for_model
from orchestrator.council_turn import calls, execute, require_four_cloud_models
from orchestrator.proxy_http import MISSING_KEYS, chat_completion, models_payload


FULL_ENV = {env: f"key-{model}" for model, env in KEY_ENV.items()}


class CouncilTurnTest(unittest.TestCase):
    def test_chairs_are_not_all_the_same_model(self):
        chairs = {chair_model(name) for name in COUNCILS}
        self.assertEqual(chairs, set(MODELS))
        self.assertNotEqual(chair_model("ceo"), chair_model("office"))
        for name in COUNCILS:
            self.assertNotEqual(hands_model(name), chair_model(name))

    def test_each_model_has_its_own_key_name(self):
        self.assertEqual(len(set(KEY_ENV.values())), 4)
        self.assertEqual(missing_model_keys({}), list(KEY_ENV.values()))
        self.assertEqual(missing_model_keys(FULL_ENV), [])

    def test_a_model_can_use_its_own_api_address(self):
        env = {"OLLAMA_URL_GLM": "https://glm.example/v1/chat/completions"}
        self.assertEqual(url_for_model("glm-5.4", env), "https://glm.example/v1/chat/completions")
        self.assertTrue(url_for_model("deepseek-v4.1-flash:1214", env).startswith("https://ollama.com/"))

    def test_thirteen_councils_are_council_models(self):
        self.assertEqual(len(COUNCILS), 13)
        self.assertIn("architect", COUNCILS)
        self.assertEqual(council_model("ceo"), "council-ceo")
        self.assertEqual(len(council_models()), 13)

    def test_a_turn_uses_four_cloud_models_and_that_councils_chair(self):
        planned = calls("ceo", False)
        self.assertEqual(len(planned), 8)
        self.assertEqual(planned[-1]["model"], chair_model("ceo"))
        self.assertEqual(len(calls("office", True)), 11)
        self.assertEqual(calls("office", False)[-1]["model"], chair_model("office"))
        require_four_cloud_models(planned)
        with self.assertRaises(ValueError):
            require_four_cloud_models([{"stage": "4", "seat": "chair", "model": MODELS[0]}])

    def test_execute_keeps_one_record_per_call(self):
        def complete(call):
            return f"{call['seat']}:{call['model']}:{call['stage']}"

        verdict, records = execute(calls("product", False), complete)
        self.assertEqual(verdict, f"chair:{chair_model('product')}:4")
        self.assertEqual(len({row["model"] for row in records if row["seat"] != "grounding"}), 4)

    def test_one_shared_key_does_not_count_as_four_model_keys(self):
        status, body = chat_completion(
            {"model": "council-ceo"},
            env={"OLLAMA_API_KEY": "shared"},
            complete=lambda *_: "nope",
        )
        self.assertEqual(status, 503)
        self.assertEqual(body["error"], MISSING_KEYS)
        self.assertEqual(len(body["missing"]), 4)

    def test_council_chat_returns_that_councils_chair_and_every_record(self):
        def complete(call, _env, _hands):
            if call["stage"] == "2":
                return json.dumps({"objections": [], "ranking": ["X", "Y"]})
            if call["stage"] == "4":
                return json.dumps({"ruling": f"{call['seat']}:{call['model']}:{call['stage']}", "reasons": ["the drafts agree on the evidence"]})
            return json.dumps({"claims": ["c"], "evidence": ["e"], "position": "ship it"})

        request = {"model": "council-design", "messages": [{"role": "user", "content": "What should we do?"}]}
        status, body = chat_completion(request, env=FULL_ENV, complete=complete)
        self.assertEqual(status, 200)
        self.assertIn(chair_model("design"), body["choices"][0]["message"]["content"])
        self.assertEqual(len(body["council_calls"]), 8)
        self.assertNotIn("key-", str(body))

    def test_models_list_includes_every_council(self):
        ids = [row["id"] for row in models_payload()["data"]]
        for name in COUNCILS:
            self.assertIn(council_model(name), ids)


if __name__ == "__main__":
    unittest.main()
