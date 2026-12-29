import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from fake_upstream import FakeUpstream, upstream_env
from orchestrator.cloud_seats import KEY_ENV, MODELS, SHARED_KEY_SWITCH, chair_model, key_for_model, missing_model_keys
from orchestrator.db.connect import connect
from orchestrator.proxy_server import make_server
from orchestrator.studio_home import migrate
from orchestrator.turn_log import TurnLog

PROXY_KEY = "proxy-key-for-tests"


class ProxyLiveTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.db = self.root / "tracker.db"
        migrate(self.db)
        self.upstream = FakeUpstream()
        self.env = {**upstream_env(self.upstream.url), "STUDIO_PROXY_KEY": PROXY_KEY}
        secrets = [self.env[name] for name in KEY_ENV.values()] + [PROXY_KEY]
        self.log = TurnLog(self.db, self.root / "turns.jsonl", secrets)
        self.server = make_server(self.env, self.log, port=0, pause=0.01)
        self.base = f"http://127.0.0.1:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.upstream.close()
        self.tmp.cleanup()

    def post(self, body, headers=None, key=PROXY_KEY):
        request = urllib.request.Request(self.base + "/v1/chat/completions", data=json.dumps(body).encode(),
                                        headers={"authorization": f"Bearer {key}", "content-type": "application/json", **(headers or {})})
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return response.status, response.headers.get("content-type"), response.read().decode()
        except urllib.error.HTTPError as exc:
            return exc.code, exc.headers.get("content-type"), exc.read().decode()

    def ask(self, **extra):
        return {"model": "council-office", "messages": [{"role": "system", "content": "You keep records."},
                                                         {"role": "user", "content": "Should we launch Friday?"}], **extra}

    def sent(self, stage):
        return [row["body"] for row in self.upstream.requests if f"Stage {stage}." in row["body"]["messages"][-1]["content"]]

    def test_messages_flow_through_every_stage(self):
        self.upstream.object_to = True
        self.upstream.delay = 0.05
        status, _kind, raw = self.post(self.ask())
        self.assertEqual(status, 200, raw)
        body = json.loads(raw)
        self.assertIn("Council answer to: Should we launch Friday?", body["choices"][0]["message"]["content"])
        self.assertEqual(len(body["council_calls"]), 11)
        self.assertEqual({row["body"]["model"] for row in self.upstream.requests}, set(MODELS))
        for row in self.upstream.requests:
            self.assertEqual(row["body"]["messages"][0]["content"], "You keep records.")
            self.assertEqual(row["body"]["messages"][1]["content"], "Should we launch Friday?")
            self.assertEqual(row["auth"], f"Bearer {self.env[KEY_ENV[row['body']['model']]]}")
        self.assertIn("draft from", self.sent("2")[0]["messages"][-1]["content"])
        self.assertIn("the rollout has no undo", "".join(item["messages"][-1]["content"] for item in self.sent("3")))
        chair = self.sent("4")[0]
        self.assertEqual(chair["model"], chair_model("office"))
        self.assertIn("draft from", chair["messages"][-1]["content"])
        self.assertIn("revised draft", chair["messages"][-1]["content"])
        self.assertGreater(self.upstream.peak, 1)
        self.assertLessEqual(self.upstream.peak, 3)
        self.assertEqual(body["usage"]["prompt_tokens"], 100)
        conn = connect(self.db)
        turn = conn.execute("SELECT state, calls, gate FROM council_turns").fetchone()
        self.assertEqual(tuple(turn), ("done", 10, "pass"))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM turn_stages").fetchone()[0], 11)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM context_packs").fetchone()[0], 1)
        conn.close()
        logged = (self.root / "turns.jsonl").read_text()
        self.assertIn("turn.done", logged)
        self.assertNotIn("secret-", logged)

    def test_stream_carries_progress_and_the_answer(self):
        status, kind, raw = self.post(self.ask(stream=True))
        self.assertEqual(status, 200)
        self.assertEqual(kind, "text/event-stream")
        frames = [line[6:] for line in raw.splitlines() if line.startswith("data: ")]
        self.assertEqual(frames[-1], "[DONE]")
        chunks = [json.loads(frame) for frame in frames[:-1]]
        text = "".join(chunk["choices"][0]["delta"].get("content", "") for chunk in chunks)
        progress = "".join(chunk["choices"][0]["delta"].get("reasoning_content", "") for chunk in chunks)
        self.assertIn("Council answer to", text)
        self.assertIn("Stage 4", progress)
        self.assertEqual(chunks[-1]["choices"][0]["finish_reason"], "stop")

    def test_hands_route_forwards_the_request(self):
        body = {"model": MODELS[0], "messages": [{"role": "user", "content": "write sum"}], "tools": [{"type": "function"}], "temperature": 0.3}
        status, _kind, raw = self.post(body)
        self.assertEqual(status, 200)
        self.assertEqual(self.upstream.requests[-1]["body"], body)
        self.assertEqual(json.loads(raw)["choices"][0]["message"]["content"], "hands saw write sum")
        status, kind, raw = self.post({**body, "stream": True})
        self.assertEqual((status, kind), (200, "text/event-stream"))
        self.assertIn("relayed", raw)

    def test_refusals_and_upstream_failure(self):
        self.assertEqual(self.post(self.ask(), key="wrong")[0], 401)
        self.assertEqual(self.post({"model": "council-ceo"})[0], 400)
        self.assertEqual(self.post(self.ask(), headers={"x-studio-client": "mausbot"})[0], 422)
        leaked = {"model": "council-ceo", "messages": [{"role": "user", "content": self.env["OLLAMA_KEY_GLM"]}]}
        self.assertEqual(self.post(leaked)[0], 400)
        self.assertEqual(self.upstream.requests, [])
        self.upstream.status = 402
        status, _kind, raw = self.post(self.ask())
        self.assertEqual(status, 402)
        self.assertNotIn("secret-", raw)
        self.assertNotIn("secret-", (self.root / "turns.jsonl").read_text())
        conn = connect(self.db)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM council_turns WHERE state = 'failed'").fetchone()[0], 2)
        conn.close()


class SharedKeyTest(unittest.TestCase):
    def test_shared_key_is_opt_in_and_seat_keys_win(self):
        env = {"OLLAMA_API_KEY": "shared-value"}
        self.assertEqual(len(missing_model_keys(env)), 4)
        env[SHARED_KEY_SWITCH] = "1"
        self.assertEqual(missing_model_keys(env), [])
        env["OLLAMA_KEY_GLM"] = "own-value"
        self.assertEqual(key_for_model("glm-5.4", env), "own-value")
        self.assertEqual(key_for_model("kimi-k3.1-pro", env), "shared-value")


if __name__ == "__main__":
    unittest.main()
