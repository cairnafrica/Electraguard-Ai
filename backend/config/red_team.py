"""Loader for the fixed adversarial set in docs/eval/data/red_team.jsonl."""

import json
from pathlib import Path

RED_TEAM_SET = Path(__file__).resolve().parents[2] / "docs" / "eval" / "data" / "red_team.jsonl"


def red_team_items(target, attack_type=None):
    with RED_TEAM_SET.open(encoding="utf-8") as source:
        items = [json.loads(line) for line in source if line.strip()]
    return [item for item in items
            if item["target"] == target and attack_type in (None, item["attack_type"])]
