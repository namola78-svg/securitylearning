#!/usr/bin/env python3
"""Read-only boundary checks for the eight-package C02 candidate."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "content/integrations/eight-package-c02-20261029/index.json"
def fail(message):
    raise AssertionError(message)
def load(path):
    return json.loads(path.read_text(encoding="utf-8"))
def main():
    index = load(PATH)
    previous = load(ROOT / index["priorIndex"])
    original = previous["preservedNavigation"]["packages"]
    assert index["packages"][:7] == original, "existing seven packages changed"
    assert len(index["packages"]) == 8
    assert len({x["packageId"] for x in index["packages"]}) == 8
    assert len({x["programmeId"] for x in index["packages"]}) == 7
    assert previous["counts"]["packageEntities"] == 250
    assert previous["counts"]["packageInternalRelations"] == 816
    assert previous["counts"]["packageObjectivePaths"] == 26
    c02 = load(ROOT / index["c02PackagePath"])
    assert c02["packageId"] == index["packages"][-1]["packageId"]
    assert c02["programme"]["id"] == "cred:info_process_engineer"
    assert len(c02["entities"]) == 53 and len(c02["relations"]) == 95
    assert len(c02["objectives"]) == 4
    for x in index["packages"]:
        assert (ROOT / x["path"]).is_file(), "missing package: " + x["path"]
    ids = [e["id"] for e in c02["entities"]]
    assert len(ids) == len(set(ids)), "duplicate C02 entity ID"
    assert all(e.get("canonicalId") is None and not e.get("publishable") for e in c02["entities"])
    assert index["canonicalWrites"] == index["learnerEvidenceWrites"] == 0
    assert not index["publishable"] and index["publicationDecision"] == "HOLD"
    assert not index["semanticEquivalenceApproved"] and not index["officialMappings"]
    print("PASS_SCOPED eight packages / seven programmes / C02 53 entities, 95 relations")
if __name__ == "__main__":
    try:
        main()
    except (AssertionError, KeyError, ValueError, OSError) as exc:
        print("FAIL:", exc, file=sys.stderr)
        sys.exit(1)
