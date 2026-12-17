"""Shared by scripts/move-ids.py and check_ids.py: which files to read, and the ID setting."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SETTING = ROOT / "id-base.json"
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv"}
CODE = {".py", ".js", ".mjs", ".cjs", ".sh"}


def setting():
    return json.loads(SETTING.read_text())


def text_files(repo):
    """Every text file in a repo, outside .git and installed packages."""
    for f in sorted(Path(repo).rglob("*")):
        if not f.is_file() or SKIP_DIRS & set(f.relative_to(repo).parts):
            continue
        try:
            yield f, f.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
