from tests.live_http import Running


def test_key_loop_trips_on_a_missing_row_an_expiry_and_a_secret():
    with Running() as api:
        conn = api.httpd.app["conn"]
        conn.execute("UPDATE capabilities SET status = 'ready' WHERE name = 'text-the-owner'")
        conn.execute(
            "INSERT INTO key_registry (id, capability, label, expires_on, secret_stored_as) VALUES ('k1', 'github-pr', 'github', '2026-12-28', 'vault-ref')"
        )
        conn.execute(
            "INSERT INTO key_registry (id, capability, label, expires_on, secret_stored_as) VALUES ('k2', 'posthog-read', 'posthog', '2027-06-01', 'sk-live')"
        )
        status, body = api.post("/v1/keys/loop", {"today": "2026-12-18"})
    trips = set(body["trips"])
    assert status == 200
    assert "ready-without-row:text-the-owner" in trips
    assert "expiry:github-pr" in trips
    assert "secret:posthog-read" in trips
    assert "expiry:posthog-read" not in trips
