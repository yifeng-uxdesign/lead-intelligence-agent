"""Held-out check for src/signals/topic_labels.py (report-only; never tune the rules to it)."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src.signals.topic_labels import ALL_LABELS, topic_labels  # noqa: E402


def main() -> None:
    cases = json.load(open(os.path.join(os.path.dirname(__file__), "heldout_labels.json")))["cases"]
    exp = hit = fp = neg = 0
    miss, fps = [], []
    for c in cases:
        got = set(topic_labels(c["text"]))
        for lab in c["expect"]:
            exp += 1
            hit += lab in got
            if lab not in got:
                miss.append((lab, c["text"]))
        for lab in c.get("forbid", []):
            neg += 1
            if lab in got:
                fp += 1
                fps.append((lab, c["text"]))
    print(f"heldout_labels cases={len(cases)} expected_labels={exp} recall={hit}/{exp} forbidden_checks={neg} false_hits={fp}")
    for lab, t in miss:
        print("  MISS", lab, "|", t)
    for lab, t in fps:
        print("  FALSE", lab, "|", t)
    unknown = {l for c in cases for l in c["expect"]} - ALL_LABELS
    assert not unknown, unknown


if __name__ == "__main__":
    main()
