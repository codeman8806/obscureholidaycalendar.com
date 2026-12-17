#!/usr/bin/env python3
"""Build play/puzzles.json for the daily holiday guessing game from holidays.json.

Run after update_holidays_from_firebase.sh:  python3 build_game_puzzles.py
The puzzle order is a fixed seeded shuffle, so re-running keeps past puzzle numbers
stable as long as no holidays are removed (new holidays are appended to the end).
"""
import json
import random
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "holidays.json"
OUT = ROOT / "play" / "puzzles.json"
SEED = 20261207

# Words that don't give the answer away, so they stay visible in clues.
KEEP = {
    "national", "international", "world", "global", "day", "days", "the", "and", "of",
    "a", "an", "to", "for", "in", "on", "your", "you", "with", "is", "it", "its",
    "be", "or", "at", "by", "my", "our", "all", "no", "not", "do", "up", "out",
    "eve", "week", "appreciation", "awareness", "celebration", "celebrate",
}
BLOCK = "▇▇▇"


def name_words(name):
    words = re.findall(r"[A-Za-z0-9]+", name.replace("’", "'"))
    return {w.lower() for w in words if w.lower() not in KEEP and len(w) >= 3}


def fold(s):
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()


def giveaway(token, words):
    """True if a word in a clue shares a root with a word of the answer (laughter ~ laugh)."""
    t = fold(token)
    for w in words:
        root = w if len(w) <= 4 else w[:4]
        if w.endswith("y") and len(w) <= 4:
            root = w[:-1]
        if t.startswith(root):
            return True
    return False


def redact(text, name):
    words = {fold(w) for w in name_words(name)}
    out = re.sub(re.escape(name), BLOCK, text, flags=re.I)
    return re.sub(r"[^\W_]+", lambda m: BLOCK if giveaway(m.group(0), words) else m.group(0), out)


def good_fact(fact, name):
    r = redact(fact, name)
    blocks = r.count(BLOCK)
    return 40 <= len(fact) <= 230 and blocks <= 2 and not r.startswith(BLOCK), blocks


def skeleton(name):
    # "Pi Day" -> "P_ D__"; keeps spaces, apostrophes and punctuation.
    return re.sub(r"[A-Za-z0-9]+", lambda m: m.group(0)[0].upper() + "_" * (len(m.group(0)) - 1), name)


def main():
    data = json.loads(SRC.read_text(encoding="utf-8"))
    names = {}
    puzzles = []
    seen = set()
    for mmdd in sorted(data["holidays"]):
        for h in data["holidays"][mmdd]:
            name = (h.get("name") or "").strip()
            if not name:
                continue
            key = name.lower()
            names.setdefault(key, {"n": name, "m": int(mmdd[:2]), "d": int(mmdd[3:])})
            if key in seen or not h.get("slug") or not h.get("emoji"):
                continue
            facts = []
            for f in h.get("funFacts") or []:
                ok, blocks = good_fact(f, name)
                if ok:
                    facts.append((blocks, len(f), redact(f, name)))
            if len(facts) < 2:
                continue
            facts.sort()
            seen.add(key)
            puzzles.append({
                "name": name,
                "slug": h["slug"],
                "m": int(mmdd[:2]),
                "d": int(mmdd[3:]),
                "emoji": h["emoji"],
                "facts": [facts[0][2], facts[1][2]],
                "skeleton": skeleton(name),
            })
    # Puzzle numbers are a contract with the website AND the mobile apps: puzzle #N must
    # stay puzzle #N forever. Existing puzzles keep their slot (a holiday removed from
    # Firebase keeps its last saved puzzle rather than shifting everything after it);
    # new holidays are shuffled and appended to the end.
    old = []
    if OUT.exists():
        old = json.loads(OUT.read_text(encoding="utf-8"))["puzzles"]
    by_slug = {p["slug"]: p for p in puzzles}
    ordered = [by_slug.get(p["slug"], p) for p in old]
    old_slugs = {p["slug"] for p in old}
    rest = sorted((p for p in puzzles if p["slug"] not in old_slugs), key=lambda p: p["slug"])
    random.Random(SEED).shuffle(rest)
    ordered += rest
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({
        "epoch": "2026-12-07",
        "names": sorted(names.values(), key=lambda x: x["n"].lower()),
        "puzzles": ordered,
    }, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(ordered)} puzzles, {len(names)} guessable names -> {OUT.relative_to(ROOT)}")
    write_emojis(ordered)
    write_names(names)


def write_names(names):
    """play/names.json: every guessable holiday name, sorted, for the guess box in the
    Holidle teaser on the homepage and guides (play/teaser.js)."""
    path = OUT.parent / "names.json"
    path.write_text(json.dumps({"n": [x["n"] for x in sorted(names.values(), key=lambda x: x["n"].lower())]},
                               ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def write_emojis(ordered):
    """play/emojis.json: just each puzzle's emoji, in puzzle order, so the homepage can
    tease today's emoji without downloading the whole puzzles.json."""
    path = OUT.parent / "emojis.json"
    path.write_text(json.dumps({"epoch": "2026-12-07", "e": [p["emoji"] for p in ordered]},
                               ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


if __name__ == "__main__":
    main()
