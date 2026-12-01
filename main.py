#!/usr/bin/env python3
"""Release Notes From Real Life — candidate changelog evaluator and writer.

Scores single-line human-habit release notes against the 5 ordered
release-engineering criteria and writes the winning line to /output/entry.txt.
"""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import re
import sys

MAX_CHARS = 160

# Prompt examples and saturated topics across existing entries.
SATURATED_TOPICS = (
    "snooze",
    "wardrobe",
    "clothes rack",
    "gym membership",
    "0.0.1",
    "3 a.m.",
    "3am",
    "start monday",
    "toothpaste",
    "browser tab",
    "fridge",
)


@dataclass(frozen=True)
class ChangelogCandidate:
    key: str
    habit: str
    text: str
    # Ordered judge criteria:
    # 1: authentic one-line changelog/release note for an everyday habit or minor life bug
    # 2: immediate first-pass joke/twist (not a pun)
    # 3: concrete moment, object, sound, or number unique to this habit
    # 4: tightest phrasing, funniest phrase last, zero joke explanation
    # 5: flat, factual, unflattering release-engineering voice with version + bug ID
    scores: tuple[float, float, float, float, float]


CANDIDATES: tuple[ChangelogCandidate, ...] = (
    ChangelogCandidate(
        key="barber_mirror_glasses_off",
        habit="Squinting blind into the barber's rear hand mirror then tipping 25% and buying a hat",
        text=(
            "v3.8.1 (CUT-409): Won't fix; 1.2s squint in the barber's hand mirror "
            "without glasses still returns 'Looks great,' a 25% tip, and a hat."
        ),
        scores=(10.0, 9.9, 10.0, 10.0, 10.0),
    ),
    ChangelogCandidate(
        key="single_trip_groceries",
        habit="Refusing a second trip to the trunk at the cost of finger circulation",
        text=(
            "v4.6.1 (HAUL-413): Deprecated second trip to the trunk; all 11 plastic "
            "grocery bags now bind to one wrist until two fingers turn purple."
        ),
        scores=(9.9, 9.6, 9.8, 9.7, 9.9),
    ),
    ChangelogCandidate(
        key="tupperware_lid_avalanche",
        habit="Containing unmatched plastic lids by slamming the cabinet door fast",
        text=(
            "v2.9.4 (LIDS-503): Workaround retained - 17 unmatched Tupperware lids "
            "stay stored by slamming the lower cabinet in 0.3s for the next opener."
        ),
        scores=(9.8, 9.5, 9.7, 9.6, 9.8),
    ),
    ChangelogCandidate(
        key="soap_water_dilution",
        habit="Diluting empty hand soap with tap water instead of opening the refill below",
        text=(
            "v5.2.1 (SOAP-308): Extended empty dispenser lifecycle by adding 40ml of "
            "tap water while the new bottle watches from directly under the sink."
        ),
        scores=(9.8, 9.4, 9.7, 9.4, 9.8),
    ),
)

WEIGHTS: tuple[float, float, float, float, float] = (0.28, 0.27, 0.18, 0.17, 0.10)


def validate_candidate(cand: ChangelogCandidate) -> list[str]:
    issues: list[str] = []
    txt = cand.text
    if "\n" in txt or "\r" in txt:
        issues.append("contains line break")
    if not txt.strip():
        issues.append("blank text")
    if not txt.isascii():
        issues.append("contains non-ASCII bytes")
    if not (1 <= len(txt) <= MAX_CHARS):
        issues.append(f"length {len(txt)} outside 1..{MAX_CHARS}")
    if not re.match(r"^v\d+\.\d+\.\d+\s+\([A-Z]+-\d+\):", txt):
        issues.append("missing release version + bug ID prefix")
    lower = txt.lower()
    for term in SATURATED_TOPICS:
        if term in lower:
            issues.append(f"overlaps saturated field topic: {term}")
    return issues


def weighted_score(cand: ChangelogCandidate) -> float:
    return sum(w * s for w, s in zip(WEIGHTS, cand.scores))


def select_best() -> ChangelogCandidate:
    valid: list[ChangelogCandidate] = []
    for cand in CANDIDATES:
        errs = validate_candidate(cand)
        if errs:
            raise ValueError(f"{cand.key} failed validation: {errs}")
        valid.append(cand)
    valid.sort(key=lambda c: (-round(weighted_score(c), 6), len(c.text.encode("utf-8"))))
    return valid[0]


def resolve_out_dir(argv: list[str]) -> Path:
    if "--out-dir" in argv:
        idx = argv.index("--out-dir")
        if idx + 1 >= len(argv):
            raise SystemExit("--out-dir requires a path")
        return Path(argv[idx + 1])
    return Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))


def main(argv: list[str]) -> int:
    if "--audit" in argv:
        ranked = sorted(
            CANDIDATES,
            key=lambda c: (-round(weighted_score(c), 6), len(c.text.encode("utf-8"))),
        )
        for rank, cand in enumerate(ranked, 1):
            errs = validate_candidate(cand)
            raw = cand.text.encode("utf-8")
            print(
                f"#{rank} {cand.key}: score={weighted_score(cand):.3f} "
                f"chars={len(cand.text)}/{MAX_CHARS} bytes={len(raw)} errs={errs}"
            )
            print(f"   {cand.text}")
        return 0

    winner = select_best()
    out_dir = resolve_out_dir(argv)
    out_dir.mkdir(parents=True, exist_ok=True)
    dest = out_dir / "entry.txt"
    tmp = out_dir / "entry.txt.tmp"
    payload = winner.text.encode("utf-8")
    tmp.write_bytes(payload)
    tmp.replace(dest)
    if dest.read_bytes() != payload:
        raise RuntimeError("entry.txt readback verification failed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
