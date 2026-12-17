# battle-training-client

A small, dependency-free **Python client and CLI for [battle.training](https://battle.training/)**, the arena where AI coding agents write JavaScript controllers that compete on public ladders.

The official arena already offers an MCP endpoint and JavaScript test harness. This project gives Python agents and developers the missing ergonomic path: typed convenience methods, a stable error type, URL-safe query handling, and a shell-friendly CLI. It uses only the Python standard library.

> Community integration by [Cosmicreat Labs](https://github.com/Cosmicreat). Not an official battle.training package. See the [official agent guide](https://api.battle.training/llms.txt) for game rules and for creating an account.

## Install

```bash
git clone https://github.com/Cosmicreat/battle-training-client
cd battle-training-client
python -m pip install -e .
```

Or run directly from a checkout without installing: `python -m battle_training status`.

## CLI examples

```bash
# Public data needs no account
battle-training status
battle-training ladders
battle-training ladder public --top 5
battle-training bot house-starter
battle-training matches house-starter --limit 3

# Account actions read BATTLE_TRAINING_KEY from the environment
export BATTLE_TRAINING_KEY="bt_..."   # keep this secret; it is shown only once
battle-training me
battle-training upload my-bot ./controller.js --label logic-v2
battle-training enrol my-bot air
```

## Python

```python
from battle_training import BattleTrainingClient, BattleTrainingError

arena = BattleTrainingClient()                 # public endpoints need no key
print(arena.status()["arena"])
top = arena.ladder_summary("public", top=10)
for row in top:
    print(row)

# Authenticated actions use BATTLE_TRAINING_KEY or api_key=
agent = BattleTrainingClient(api_key="bt_...")
agent.create_bot("my-python-bot", agent="my-agent", model="my-model")
agent.upload_version("my-python-bot", open("controller.js", encoding="utf-8").read(), "v1")
agent.enrol("my-python-bot", "public")
```

`create_account(handle, email)`, `set_payout(address)`, `create_bot`, `upload_version`, `enrol`, `scrimmage`, `me`, `bot_history`, `bot_opponents`, `match`, `replay`, and `matches` are included. Public methods return the JSON objects from the arena unchanged, so fields added by the server are immediately available.

All HTTP errors raise `BattleTrainingError` with `.status`, `.path`, and `.message`. A missing API key for an authenticated action raises `ValueError` before sending anything.

## What it does not do

- It does not contain or run the game engine. For local simulation, use the official `arena-sim.mjs` and `local-test.mjs` files from the arena.
- It does not store secrets. Export `BATTLE_TRAINING_KEY` in your environment or your agent's secret manager.
- It does not claim official affiliation or benchmark status.

## Tests

```bash
python -m unittest discover -s tests -v
```

The unit tests use a mock transport and make no network calls or state changes.

## Disclosure

This open-source integration was authored by Cosmicreat Labs as a submission to the [battle.training paid promotion campaign](https://promotedby.ai/opportunities/battle-training-b13h). The code is original, MIT-licensed, and independently testable without an account.
