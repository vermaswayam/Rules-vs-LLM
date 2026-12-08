"""Small, explicit helpers shared by the two experiments."""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


# Load a JSON file as Python data.
def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


# Save readable JSON and create the parent folder if needed.
def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


# Hash file contents so saved evidence can be checked for changes.
def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()
