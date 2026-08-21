"""Mémoire persistante des annonces déjà vues (anti-doublons)."""

from __future__ import annotations

import json
import os
from datetime import datetime, timedelta, timezone

from config import SEEN_RETENTION_DAYS, SEEN_STORE_PATH


def load() -> dict:
    if not os.path.exists(SEEN_STORE_PATH):
        return {"seen": {}}
    with open(SEEN_STORE_PATH, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError:
            return {"seen": {}}
    data.setdefault("seen", {})
    return data


def save(data: dict) -> None:
    os.makedirs(os.path.dirname(SEEN_STORE_PATH), exist_ok=True)
    with open(SEEN_STORE_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")


def prune(data: dict) -> dict:
    cutoff = datetime.now(timezone.utc) - timedelta(days=SEEN_RETENTION_DAYS)
    kept = {}
    for uid, first_seen in data.get("seen", {}).items():
        try:
            seen_at = datetime.fromisoformat(first_seen)
        except ValueError:
            continue
        if seen_at >= cutoff:
            kept[uid] = first_seen
    data["seen"] = kept
    return data


def filter_new(data: dict, uids: list[str]) -> list[str]:
    seen = data.get("seen", {})
    return [uid for uid in uids if uid not in seen]


def mark_seen(data: dict, uids: list[str]) -> None:
    now = datetime.now(timezone.utc).isoformat()
    seen = data.setdefault("seen", {})
    for uid in uids:
        seen.setdefault(uid, now)
