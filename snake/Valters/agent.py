"""Tournament agent for Valters' Snake."""

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))

from snake_env import ACTIONS, basic_features

AGENT_NAME = "Valters Q"
TABLE_PATH = HERE / "q_table.json"

if not TABLE_PATH.exists():
    raise FileNotFoundError(f"Missing {TABLE_PATH}; run train.py first.")

payload = json.loads(TABLE_PATH.read_text(encoding="utf-8"))
if payload.get("format_version") != 1:
    raise ValueError("Unsupported q_table.json format.")
_Q_VALUES = payload["q_values"]


def act(view) -> int:
    state = ",".join(str(value) for value in basic_features(view))
    row = _Q_VALUES.get(state)
    if row is None:
        return 0
    if len(row) != len(ACTIONS) or any(not math.isfinite(value) for value in row):
        raise ValueError("Invalid Q-table row.")
    return max(ACTIONS, key=lambda action: row[action])
