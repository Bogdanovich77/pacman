"""High scores persistence module.

Stores and retrieves high scores from a local JSON file
at ~/.pacman/highscores.json.
"""

import json
from pathlib import Path

SCORES_DIR: Path = Path.home() / ".pacman"
SCORES_FILE: Path = SCORES_DIR / "highscores.json"
MAX_SCORES: int = 10


def load_high_scores() -> list[dict]:
    """Load high scores from disk.

    Returns a list of dicts sorted by score descending.
    Each dict has keys: "name" (str), "score" (int), "level" (int).
    Returns an empty list if the file is missing or contains invalid JSON.
    """
    try:
        data = json.loads(SCORES_FILE.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return []
    if not isinstance(data, list):
        return []
    return sorted(data, key=lambda entry: entry["score"], reverse=True)


def save_high_scores(scores: list[dict]) -> None:
    """Save high scores to disk.

    Creates the scores directory if it doesn't exist.
    Only keeps the top MAX_SCORES entries, sorted by score descending.
    """
    sorted_scores = sorted(scores, key=lambda entry: entry["score"], reverse=True)
    trimmed = sorted_scores[:MAX_SCORES]
    SCORES_DIR.mkdir(parents=True, exist_ok=True)
    SCORES_FILE.write_text(
        json.dumps(trimmed, indent=2) + "\n",
        encoding="utf-8",
    )


def is_high_score(score: int) -> bool:
    """Check whether a score qualifies for the high score list.

    Returns True if the list has fewer than MAX_SCORES entries
    or if the given score exceeds the lowest recorded high score.
    """
    current = load_high_scores()
    if len(current) < MAX_SCORES:
        return True
    return score > current[-1]["score"]


def add_high_score(name: str, score: int, level: int) -> list[dict]:
    """Add a new high score entry, save, and return the updated list.

    The new entry is merged into the existing scores, sorted by score
    descending, trimmed to MAX_SCORES, and persisted to disk.
    """
    current = load_high_scores()
    current.append({"name": name, "score": score, "level": level})
    current.sort(key=lambda entry: entry["score"], reverse=True)
    current = current[:MAX_SCORES]
    save_high_scores(current)
    return current
