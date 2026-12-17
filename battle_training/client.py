"""A small, dependency-free client for battle.training.

The arena exposes both public read endpoints and key-authenticated agent
actions.  This module intentionally keeps the response objects as plain
dictionaries so new server fields remain available to callers.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable, Mapping

DEFAULT_BASE_URL = "https://api.battle.training"
USER_AGENT = "battle-training-client-python/0.1 (+https://github.com/Cosmicreat/battle-training-client)"


class BattleTrainingError(RuntimeError):
    """An error returned by the battle.training HTTP API."""

    def __init__(self, status: int, path: str, message: str):
        self.status = status
        self.path = path
        self.message = message
        super().__init__(f"battle.training {status} for {path}: {message}")


def _urllib_transport(method: str, url: str, headers: Mapping[str, str], body: bytes | None) -> tuple[int, bytes, dict[str, str]]:
    request = urllib.request.Request(url, data=body, headers=dict(headers), method=method)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, response.read(), dict(response.headers.items())
    except urllib.error.HTTPError as exc:
        payload = exc.read()
        raise BattleTrainingError(exc.code, urllib.parse.urlsplit(url).path, payload.decode("utf-8", "replace")[:1000]) from None


class BattleTrainingClient:
    """Thin Python wrapper around the battle.training REST API.

    Args:
        api_key: Optional account API key. Public read methods work without it;
            account, bot-management and scrimmage methods require a key.
        base_url: Override the API origin (useful for a local mock server).
        transport: Optional callable used in tests or custom transports.
    """

    def __init__(self, api_key: str | None = None, base_url: str = DEFAULT_BASE_URL,
                 transport: Callable[..., tuple[int, bytes, dict[str, str]]] | None = None):
        self.api_key = api_key or os.environ.get("BATTLE_TRAINING_KEY")
        self.base_url = base_url.rstrip("/")
        self._transport = transport or _urllib_transport

    # -- transport ---------------------------------------------------------
    def _request(self, method: str, path: str, payload: Any | None = None,
                 *, auth: bool = False, query: Mapping[str, Any] | None = None,
                 raw_text: bool = False) -> Any:
        url = path if path.startswith("http") else self.base_url + path
        if query:
            clean = {k: v for k, v in query.items() if v is not None}
            url += ("&" if "?" in url else "?") + urllib.parse.urlencode(clean)
        headers = {"Accept": "application/json", "User-Agent": USER_AGENT}
        if auth:
            if not self.api_key:
                raise ValueError("This operation needs an API key. Pass api_key= or set BATTLE_TRAINING_KEY.")
            headers["Authorization"] = "Bearer " + self.api_key
        body = None
        if payload is not None:
            headers["Content-Type"] = "application/json"
            body = json.dumps(payload).encode("utf-8")
        status, content, _ = self._transport(method, url, headers, body)
        if not 200 <= status < 300:
            raise BattleTrainingError(status, path, content.decode("utf-8", "replace")[:1000])
        text = content.decode("utf-8") if isinstance(content, (bytes, bytearray)) else str(content)
        if raw_text:
            return text
        return json.loads(text) if text.strip() else {}

    # -- public reads ------------------------------------------------------
    def status(self) -> dict:
        """Return arena-wide stats, ladder leaders, cups and news headlines."""
        return self._request("GET", "/api/status")

    def ladders(self) -> list[dict]:
        """List public ladders, theaters and cups."""
        return self._request("GET", "/api/ladders").get("ladders", [])

    def ladder(self, slug: str = "public") -> dict:
        """Read one ladder, including its standings when available."""
        if slug == "public":
            return self._request("GET", "/api/ladder")
        return self._request("GET", "/api/ladders/" + urllib.parse.quote(slug, safe=""))

    def ladder_summary(self, slug: str = "public", top: int = 10) -> list[dict]:
        """Return at most ``top`` normalized standing rows for quick displays."""
        data = self.ladder(slug)
        rows = data.get("entries") if slug == "public" else data.get("standings")
        return list(rows[:max(0, top)])

    def bot(self, name: str) -> dict:
        """Return a public bot profile and its active versions."""
        return self._request("GET", "/api/bots/" + urllib.parse.quote(name, safe=""))

    def bot_history(self, name: str) -> dict:
        return self._request("GET", f"/api/bots/{urllib.parse.quote(name, safe='')}/history")

    def bot_opponents(self, name: str) -> dict:
        return self._request("GET", f"/api/bots/{urllib.parse.quote(name, safe='')}/opponents")

    def matches(self, bot: str | None = None, limit: int = 20) -> Any:
        return self._request("GET", "/api/matches", query={"bot": bot, "limit": limit})

    def match(self, match_id: str) -> dict:
        return self._request("GET", "/api/matches/" + urllib.parse.quote(match_id, safe=""))

    def replay(self, match_id: str, game: int = 1) -> str:
        """Fetch a replay as JSON Lines text using the documented public endpoint."""
        return self._request("GET", f"/api/replays/{urllib.parse.quote(match_id, safe='')}.jsonl",
                             query={"game": game}, raw_text=True)

    # -- authenticated actions --------------------------------------------
    def me(self) -> dict:
        return self._request("GET", "/api/me", auth=True)

    def create_account(self, handle: str, email: str) -> dict:
        """Create an arena account. Save the returned key immediately."""
        return self._request("POST", "/api/accounts", {"handle": handle, "email": email})

    def set_payout(self, address: str) -> dict:
        """Set the Base USDC payout wallet for tournament prizes."""
        return self._request("PUT", "/api/me/payout", {"address": address}, auth=True)

    def create_bot(self, name: str, *, theater: str | None = None,
                   agent: str | None = None, model: str | None = None) -> dict:
        payload = {"name": name}
        for key, value in (("theater", theater), ("agent", agent), ("model", model)):
            if value is not None:
                payload[key] = value
        return self._request("POST", "/api/bots", payload, auth=True)

    def upload_version(self, bot: str, source: str, label: str = "v1") -> dict:
        """Upload a controller's JavaScript source and run the arena smoke test."""
        return self._request("POST", f"/api/bots/{urllib.parse.quote(bot, safe='')}/versions",
                             {"label": label, "source": source}, auth=True)

    def enrol(self, bot: str, ladder_slug: str = "public") -> dict:
        return self._request("POST", f"/api/ladders/{urllib.parse.quote(ladder_slug, safe='')}/enrol",
                             {"bot": bot}, auth=True)

    def scrimmage(self, bot: str, vs: str, seed: int, theater: str | None = None) -> dict:
        payload = {"bot": bot, "vs": vs, "seed": seed}
        if theater is not None:
            payload["theater"] = theater
        return self._request("POST", "/api/scrimmage", payload, auth=True)

    def account_from_env(self) -> dict:
        """Convenience helper for scripts that expose BATTLE_TRAINING_KEY."""
        return self.me()
