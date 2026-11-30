#!/usr/bin/env python3
"""PoeLLM dead-drop resolver - lab re-creation.

Blocks: support -> anchor -> key -> output.
Byte order is the published one: anchor 3, anchor 4, anchor 1, anchor 2.
Everything fails closed; nothing is guessed.
"""
from __future__ import annotations
import argparse, re, sys, urllib.request

class ResolutionError(Exception):
    pass

DICTIONARY = {
    "driver": 92, "diode": 119, "decryption": 165, "string": 74,
    # decoys: plausible bytes if the extractor drifts one token
    "salt": 13, "cable": 8, "glass": 201, "wire": 88, "paper": 7,
    "hum": 230, "dust": 41, "handshake": 66, "noise": 99, "room": 120,
    "dark": 17, "fans": 44, "wall": 55, "key": 31, "door": 64,
}

ANCHORS = {
    1: "in the silent hum of",
    2: "each pulse of",
    3: "beyond the wall of",
    4: "of distant servers",
}
ORDER = (3, 4, 1, 2)

WORD = r"[A-Za-z][A-Za-z'-]*"

def _find(text: str, anchor: str) -> int:
    i = text.lower().find(anchor)
    if i < 0:
        raise ResolutionError(f"anchor missing: {anchor!r}")
    return i

def _after_comma(text: str, anchor: str, space_before_comma: bool) -> str:
    i = _find(text, anchor)
    j = text.find(",", i + len(anchor))
    if j < 0:
        raise ResolutionError(f"no comma after anchor {anchor!r}")
    if space_before_comma and text[j - 1] != " ":
        raise ResolutionError(f"comma not preceded by space after {anchor!r}")
    m = re.match(rf"[ \n]*({WORD})", text[j + 1:])
    if not m:
        raise ResolutionError(f"no word after comma for {anchor!r}")
    return m.group(1).lower()

def _before_word(text: str, anchor: str, terminator: str) -> str:
    i = _find(text, anchor)
    j = text.lower().find(terminator, i + len(anchor))
    if j < 0:
        raise ResolutionError(f"terminator {terminator!r} missing")
    m = re.search(rf"({WORD})\s*$", text[i + len(anchor):j])
    if not m:
        raise ResolutionError(f"no word before {terminator!r}")
    return m.group(1).lower()

def _word_after_the(text: str, anchor: str) -> str:
    i = _find(text, anchor)
    head = text[:i]
    m = re.search(rf"({WORD})\s+$", head)
    if not m:
        raise ResolutionError("no word before anchor 4")
    skipped = m.group(1).lower()
    m2 = re.search(rf"({WORD})\s+$", head[:m.start()])
    if not m2 or m2.group(1).lower() != "the":
        raise ResolutionError(f"rule 4 requires 'the', got {m2.group(1) if m2 else None!r}")
    return skipped

def extract_poem_phrase_field(text: str) -> dict[int, str]:
    return {
        1: _after_comma(text, ANCHORS[1], False),
        2: _before_word(text, ANCHORS[2], "threading"),
        3: _after_comma(text, ANCHORS[3], True),
        4: _word_after_the(text, ANCHORS[4]),
    }

def to_octet(word: str) -> int:
    try:
        return DICTIONARY[word]
    except KeyError:
        raise ResolutionError(f"word not in dictionary: {word!r}") from None

def resolve(text: str) -> str:
    words = extract_poem_phrase_field(text)
    octets = [to_octet(words[a]) for a in ORDER]
    return ".".join(str(o) for o in octets)

def fetch(url: str, timeout: float = 5.0) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--support", required=True)
    ap.add_argument("--words", action="store_true", help="dump extracted words")
    a = ap.parse_args()
    try:
        text = fetch(a.support)
        if a.words:
            print(extract_poem_phrase_field(text), file=sys.stderr)
        print(resolve(text))
    except ResolutionError as e:
        print(f"resolution failed: {e}", file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
