"""The data ID address, read from id-base.json. Generators build every @id from ID_BASE and never type it in."""
import json
from pathlib import Path

SETTING = Path(__file__).resolve().parent / "id-base.json"
_SETTING = json.loads(SETTING.read_text())
ID_BASE = _SETTING["idBase"]  # ends with "/id/"
RETIRED = _SETTING.get("retired", [])


def current_id(value):
    """The same ID at today's address: an ID from before a move (a retired address) names the same thing."""
    for old in RETIRED:
        if value.startswith(old):
            return ID_BASE + value[len(old):]
    return value
