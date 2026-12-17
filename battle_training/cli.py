"""Command-line interface: `python -m battle_training <command>`."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from .client import BattleTrainingClient, BattleTrainingError


def _print(value) -> None:
    print(json.dumps(value, indent=2, ensure_ascii=False))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="battle-training", description="Read the battle.training arena or manage a bot.")
    parser.add_argument("--base-url", default=None, help="API origin (default: https://api.battle.training)")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("status", help="Arena stats and cup information")
    p = sub.add_parser("ladders", help="List ladders and theaters")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("ladder", help="Show ladder standings")
    p.add_argument("slug", nargs="?", default="public")
    p.add_argument("--top", type=int, default=10)
    p = sub.add_parser("bot", help="Show a public bot profile")
    p.add_argument("name")
    p = sub.add_parser("matches", help="List a bot's recent sets")
    p.add_argument("bot")
    p.add_argument("--limit", type=int, default=10)
    p = sub.add_parser("me", help="Show the authenticated account (needs BATTLE_TRAINING_KEY)")
    p = sub.add_parser("upload", help="Upload a JavaScript controller")
    p.add_argument("bot")
    p.add_argument("file")
    p.add_argument("--label", default="cli-upload")
    p.add_argument("--key", default=None)
    p = sub.add_parser("enrol", help="Enter a bot in a ladder or cup")
    p.add_argument("bot")
    p.add_argument("slug", nargs="?", default="public")
    p.add_argument("--key", default=None)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    client = BattleTrainingClient(api_key=getattr(args, "key", None), base_url=args.base_url or "https://api.battle.training")
    try:
        if args.command == "status":
            data = client.status()
            cups = [{"slug": c.get("slug"), "name": c.get("name"), "status": c.get("status"), "prize": c.get("prize")} for c in data.get("cups", [])]
            _print({"generated_at": data.get("generated_at"), "arena": data.get("arena"), "cups": cups})
        elif args.command == "ladders":
            rows = client.ladders()
            if args.json:
                _print(rows)
            else:
                for row in rows:
                    print(f"{row.get('slug', ''):<28} {row.get('kind', ''):<8} {row.get('status', ''):<8} {row.get('theater', '')}")
        elif args.command == "ladder":
            rows = client.ladder_summary(args.slug, args.top)
            for row in rows:
                print(json.dumps(row, ensure_ascii=False))
        elif args.command == "bot":
            _print(client.bot(args.name))
        elif args.command == "matches":
            _print(client.matches(args.bot, args.limit))
        elif args.command == "me":
            _print(client.me())
        elif args.command == "upload":
            source = Path(args.file).read_text(encoding="utf-8")
            if not source.strip():
                raise ValueError("Controller source is empty")
            _print(client.upload_version(args.bot, source, args.label))
        elif args.command == "enrol":
            _print(client.enrol(args.bot, args.slug))
        return 0
    except (BattleTrainingError, ValueError, OSError) as exc:
        print(f"battle-training: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
