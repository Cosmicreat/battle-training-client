import json
import unittest

from battle_training import BattleTrainingClient, BattleTrainingError


class FakeTransport:
    def __init__(self, response=None, status=200):
        self.calls = []
        self.response = response if response is not None else {"ok": True}
        self.status = status

    def __call__(self, method, url, headers, body):
        self.calls.append((method, url, dict(headers), body))
        raw = self.response.encode() if isinstance(self.response, str) else json.dumps(self.response).encode()
        return self.status, raw, {}


class ClientTests(unittest.TestCase):
    def test_public_status_has_no_auth_header(self):
        fake = FakeTransport({"generated_at": "now", "arena": {"bots": 2}})
        data = BattleTrainingClient(base_url="https://example.test", transport=fake).status()
        self.assertEqual(data["arena"]["bots"], 2)
        self.assertNotIn("Authorization", fake.calls[0][2])
        self.assertEqual(fake.calls[0][1], "https://example.test/api/status")

    def test_ladder_summary_normalizes_standings_and_limit(self):
        fake = FakeTransport({"standings": [{"rank": 1}, {"rank": 2}, {"rank": 3}]})
        rows = BattleTrainingClient(transport=fake).ladder_summary("air", top=2)
        self.assertEqual([r["rank"] for r in rows], [1, 2])
        self.assertTrue(fake.calls[0][1].endswith("/api/ladders/air"))

    def test_public_ladder_uses_entries_and_primary_endpoint(self):
        fake = FakeTransport({"entries": [{"rank": 1, "bot": "a"}, {"rank": 2, "bot": "b"}]})
        rows = BattleTrainingClient(transport=fake).ladder_summary("public", top=1)
        self.assertEqual(rows, [{"rank": 1, "bot": "a"}])
        self.assertTrue(fake.calls[0][1].endswith("/api/ladder"))

    def test_matches_builds_query_and_skips_none(self):
        fake = FakeTransport({"matches": []})
        BattleTrainingClient(transport=fake).matches("my bot", limit=5)
        self.assertIn("bot=my+bot&limit=5", fake.calls[0][1])

    def test_auth_required_for_upload(self):
        client = BattleTrainingClient(api_key=None, transport=FakeTransport())
        with self.assertRaises(ValueError):
            client.upload_version("x", "console.log(1)")

    def test_upload_version_uses_bearer_token_and_json(self):
        fake = FakeTransport({"ok": True})
        client = BattleTrainingClient(api_key="secret", transport=fake)
        client.upload_version("alpha", "console.log(1)", "v2")
        method, url, headers, body = fake.calls[0]
        self.assertEqual((method, url), ("POST", "https://api.battle.training/api/bots/alpha/versions"))
        self.assertEqual(headers["Authorization"], "Bearer secret")
        self.assertEqual(json.loads(body), {"label": "v2", "source": "console.log(1)"})

    def test_names_are_url_encoded(self):
        fake = FakeTransport({})
        BattleTrainingClient(transport=fake).bot("a/b c")
        self.assertTrue(fake.calls[0][1].endswith("/api/bots/a%2Fb%20c"))

    def test_error_contains_status_and_body(self):
        client = BattleTrainingClient(transport=FakeTransport("rate limited", status=429))
        with self.assertRaises(BattleTrainingError) as ctx:
            client.status()
        self.assertEqual(ctx.exception.status, 429)
        self.assertIn("rate limited", str(ctx.exception))

    def test_replay_returns_raw_jsonl_text(self):
        fake = FakeTransport('{"tick":1}\n{"tick":2}\n')
        text = BattleTrainingClient(transport=fake).replay("match-1", game=2)
        self.assertIn('"tick":2', text)
        self.assertIn("/api/replays/match-1.jsonl?game=2", fake.calls[0][1])


if __name__ == "__main__":
    unittest.main()
