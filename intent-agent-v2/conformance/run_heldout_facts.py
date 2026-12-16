"""Report-only: score the rule-based fact extractor on conformance/heldout_facts.json.

usage: python3 conformance/run_heldout_facts.py [path]   (never gates CI; never tune rules to it)
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.signals.fact_extractor import extract_facts  # noqa: E402


# Supporting fields extracted alongside a primary field; the held-out spec does not list them,
# so they are not counted as false facts. (Added after the first run; both runs are recorded.)
AUX = {"inquiry_volume_monthly", "region", "crm_tool", "contact_domain_type"}


def main(path: str | None = None) -> dict:
    doc = json.loads(Path(path or Path(__file__).parent / "heldout_facts.json").read_text())
    tp = defaultdict(int); fn = defaultdict(int); fp = defaultdict(int)
    fails = []
    for c in doc["cases"]:
        got = {f.field: f.value for f in extract_facts(c["u"]) if f.status == "stated"}
        bad = []
        for k, v in c["expect"].items():
            if got.get(k) == v:
                tp[k] += 1
            else:
                fn[k] += 1; bad.append(f"{k}: want {v!r} got {got.get(k)!r}")
        for k in c["expect_none"]:
            if k in got:
                fp[k] += 1; bad.append(f"{k}: must be absent, got {got[k]!r}")
        extra = set(got) - set(c["expect"]) - set(c["expect_none"]) - AUX
        for k in extra:
            fp[k] += 1; bad.append(f"{k}: unexpected {got[k]!r}")
        if bad:
            fails.append((c["id"], c["u"], bad))
    total_tp, total_fn, total_fp = sum(tp.values()), sum(fn.values()), sum(fp.values())
    recall = total_tp / (total_tp + total_fn) if total_tp + total_fn else None
    precision = total_tp / (total_tp + total_fp) if total_tp + total_fp else None
    print(f"heldout_facts  cases={len(doc['cases'])} expected_facts={total_tp + total_fn} "
          f"recall={recall:.3f} precision={precision:.3f} false_facts={total_fp}")
    for fid, u, bad in fails:
        print(f"  FAIL {fid}: {u!r}\n       " + "; ".join(bad))
    return dict(recall=recall, precision=precision, fails=len(fails))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
