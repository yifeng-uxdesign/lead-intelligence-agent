"""Soul v2 traceability (iteration 5, step 2).

Every clause in src/core/soul.md (values 1-10 as V1..V10, conversation rules CR-1..CR-8) must have an entry in
conformance/soul_trace.json saying honestly whether behavior and tests exist. The check fails when a clause is added
or removed in the soul without the trace being updated, when a trace entry points at a test that does not exist,
or when code cites a clause that the soul no longer has. It does not judge whether a test is good.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOUL = (ROOT / "src/core/soul.md").read_text(encoding="utf-8")
TRACE = json.loads((ROOT / "conformance/soul_trace.json").read_text(encoding="utf-8"))
STATUSES = {"covered", "partial", "not_built", "no_test"}


def _soul_ids() -> set:
    ids = {f"V{n}" for n in re.findall(r"^### (\d+)\.", SOUL, flags=re.M)}
    ids |= {f"CR-{n}" for n in re.findall(r"\*\*CR-(\d+)\b", SOUL)}
    return ids


def _clauses() -> dict:
    return {k: v for k, v in TRACE.items() if not k.startswith("_")}


def test_every_soul_clause_has_a_trace_entry_and_no_entry_is_stale() -> None:
    assert _soul_ids() == set(_clauses()), (
        f"missing in trace: {sorted(_soul_ids() - set(_clauses()))}; stale: {sorted(set(_clauses()) - _soul_ids())}")
    assert len(_soul_ids()) == 18


def test_statuses_are_valid_and_notes_are_honest() -> None:
    for cid, e in _clauses().items():
        assert e["status"] in STATUSES, cid
        if e["status"] in ("covered", "partial"):
            assert e["tests"], f"{cid} claims tests but lists none"
        if e["status"] in ("partial", "not_built", "no_test"):
            assert e.get("note"), f"{cid} needs a note saying what is missing"
        if e["status"] in ("not_built", "no_test"):
            assert not e["tests"], f"{cid} is {e['status']} but lists tests"


def test_listed_tests_exist() -> None:
    for cid, e in _clauses().items():
        for ref in e["tests"]:
            path, _, func = ref.partition("::")
            f = ROOT / path
            assert f.exists(), f"{cid}: {path} does not exist"
            if func:
                assert re.search(rf"def {re.escape(func)}\b", f.read_text(encoding="utf-8")), f"{cid}: {ref} not found"


def test_code_only_cites_clauses_the_soul_has() -> None:
    cited = set()
    for p in (ROOT / "src").rglob("*.py"):
        cited |= {f"CR-{n}" for n in re.findall(r"\bCR-(\d+)\b", p.read_text(encoding="utf-8"))}
    assert cited <= _soul_ids(), sorted(cited - _soul_ids())
