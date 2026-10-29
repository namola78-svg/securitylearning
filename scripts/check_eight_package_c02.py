#!/usr/bin/env python3
"""Fail-closed read-only checks for the eight-package C02 editorial candidate.

This is a scoped structural gate, NOT a replacement for source-hash,
JSON Schema, RDF/SHACL, full repository identity, or remote CI validation.
"""
import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX_PATH = ROOT / "content/integrations/eight-package-c02-20261029/index.json"


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def load(path):
    path = Path(path).resolve()
    require(path.is_relative_to(ROOT.resolve()), "path escapes repository")
    return json.loads(path.read_text(encoding="utf-8"))


def resolve_in_root(relative):
    """Resolve only repository-owned, relative file paths."""
    relative = Path(relative)
    require(not relative.is_absolute(), "absolute repository path not allowed")
    resolved = (ROOT / relative).resolve()
    require(resolved.is_relative_to(ROOT.resolve()), "path escapes repository")
    return resolved


def git_blob_sha(path):
    """Compute Git's SHA-1 blob identifier from the exact on-disk bytes."""
    return git_blob_sha_from_bytes(path.read_bytes())


def git_blob_sha_from_bytes(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + bytes([0]) + data).hexdigest()


def verify_pinned_checkout(path, expected_sha, committed_bytes):
    """Require the pin to identify HEAD and checkout bytes to match except EOLs."""
    committed_sha = hashlib.sha1(
        b"blob " + str(len(committed_bytes)).encode("ascii") + bytes([0]) + committed_bytes
    ).hexdigest()
    require(committed_sha == expected_sha, "committed Git blob does not match source pin")
    checkout = path.read_bytes()
    normalize_eol = lambda data: data.replace(b"\r\n", b"\n")
    require(normalize_eol(checkout) == normalize_eol(committed_bytes),
            "checkout source differs from pinned committed source")


def verify_pinned_git_path(path, expected_sha):
    relative = path.resolve().relative_to(ROOT.resolve()).as_posix()
    committed = subprocess.run(
        ["git", "show", "HEAD:" + relative], cwd=ROOT,
        check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    ).stdout
    verify_pinned_checkout(path, expected_sha, committed)


def ids_of(package):
    entities = package["entities"]
    require(isinstance(entities, list), "entities must be a list")
    ids = [item["id"] for item in entities]
    require(len(ids) == len(set(ids)), "duplicate entity ID within package")
    return ids


def require_no_cross_package_collision(package_ids, existing_ids):
    collision = package_ids & existing_ids
    if collision:
        raise AssertionError("cross-package duplicate editorial ID: " + sorted(collision)[0])


def counts_from_c02(index, key):
    return index["c02Counts"][key]


def main():
    index = load(INDEX_PATH)
    previous = load(resolve_in_root(index["priorIndex"]))
    original = previous["preservedNavigation"]["packages"]
    overlay = load(resolve_in_root("content/integrations/c02-navigation-overlay-20261029/index.json"))
    require(overlay["sourceHeads"] == index["sourceHeads"], "overlay source HEAD drift")
    require(overlay["baseIndexPath"] == index["priorIndex"], "overlay base index drift")
    require(overlay["c02PackagePath"] == index["c02PackagePath"], "overlay C02 path drift")
    verify_pinned_git_path(resolve_in_root(index["priorIndex"]), overlay["sourceBlobShas"]["priorIndex"])
    verify_pinned_git_path(resolve_in_root(index["c02PackagePath"]), overlay["sourceBlobShas"]["c02Package"])
    require(len(overlay["c02ObjectivePaths"]) == index["c02Counts"]["objectives"],
            "overlay objective path count mismatch")
    require(overlay["publicationDecision"] == "HOLD"
            and overlay["rightsStatus"] == "UNKNOWN"
            and overlay["canonicalWrites"] == overlay["learnerEvidenceWrites"] == 0
            and overlay["publishable"] is False
            and overlay["officialMappings"] == []
            and overlay["semanticEquivalenceApproved"] is False,
            "overlay authority boundary violated")
    packages = index["packages"]
    require(packages[:7] == original, "existing seven package entries changed")
    require(len(packages) == index["independentPackages"] == 8, "package count mismatch")
    require(len({p["packageId"] for p in packages}) == 8, "duplicate package ID")
    require(len({p["programmeId"] for p in packages}) == index["programmesWithPackages"] == 7,
            "programme count mismatch")
    previous_counts = previous["counts"]
    preserved = index["preservedCounts"]
    for key, prior_key in (("entities", "packageEntities"),
                           ("internalRelations", "packageInternalRelations"),
                           ("objectivePaths", "packageObjectivePaths")):
        require(preserved[key] == previous_counts[prior_key],
                "preserved count mismatch: " + key)
    require(preserved["packages"] == 7, "preserved package count mismatch")
    require(index["sourceHeads"]["pr137"] and index["sourceHeads"]["pr143"],
            "missing pinned upstream HEAD")

    all_ids = set()
    total_entities = 0
    total_relations = 0
    c02 = None
    for entry in packages:
        path = resolve_in_root(entry["path"])
        require(path.is_file(), "missing package: " + entry["path"])
        package = load(path)
        require(package["packageId"] == entry["packageId"],
                "package ID mismatch: " + entry["path"])
        require(package["programme"]["id"] == entry["programmeId"],
                "programme mismatch: " + entry["path"])
        package_ids = set(ids_of(package))
        total_entities += len(package_ids)
        total_relations += len(package["relations"])
        require_no_cross_package_collision(package_ids, all_ids)
        all_ids.update(package_ids)
        relation_signatures = set()
        for relation in package["relations"]:
            require(relation["source"] in package_ids and relation["target"] in package_ids,
                    "dangling relation in " + entry["path"])
            signature = (relation["source"], relation["predicate"], relation["target"])
            require(signature not in relation_signatures,
                    "duplicate relation in " + entry["path"])
            relation_signatures.add(signature)
            require(relation.get("state") == "PROPOSED"
                    and relation.get("canonicalRelationId") is None
                    and relation.get("officialMapping") is False,
                    "unapproved relation promotion in " + entry["path"])
        if entry["path"] == index["c02PackagePath"]:
            c02 = package

    require(total_entities == preserved["entities"] + counts_from_c02(index, "entities"),
            "total entity count mismatch")
    require(total_relations == preserved["internalRelations"] + counts_from_c02(index, "internalRelations"),
            "total relation count mismatch")
    require(c02 is not None and packages[-1]["path"] == index["c02PackagePath"],
            "C02 must be final package")
    require(c02["programme"]["id"] == "cred:info_process_engineer",
            "unexpected C02 programme")
    c02_ids = set(ids_of(c02))
    counts = index["c02Counts"]
    require(len(c02_ids) == counts["entities"] == 53, "C02 entity count mismatch")
    require(len(c02["relations"]) == counts["internalRelations"] == 95,
            "C02 relation count mismatch")
    require(len(c02["objectives"]) == counts["objectives"] == 4,
            "C02 objective count mismatch")
    require(set(o["id"] for o in c02["objectives"]) <= c02_ids,
            "C02 objective absent from entities")
    signatures = []
    for relation in c02["relations"]:
        source, target, predicate = relation["source"], relation["target"], relation["predicate"]
        require(source in c02_ids and target in c02_ids,
                "dangling C02 relation: " + source + " -> " + target)
        require(relation["state"] == "PROPOSED"
                and relation.get("canonicalRelationId") is None
                and relation.get("officialMapping") is False,
                "unapproved C02 relation promotion")
        signatures.append((source, predicate, target))
    require(len(signatures) == len(set(signatures)), "duplicate C02 relation")
    require(all(e.get("canonicalId") is None and e.get("publishable") is False
                and e.get("publicationDecision") == "HOLD"
                for e in c02["entities"]), "C02 entity promoted")
    require(index["rightsStatus"] == "UNKNOWN"
            and index["canonicalWrites"] == index["learnerEvidenceWrites"] == 0
            and index["publicationDecision"] == "HOLD"
            and index["publishable"] is False
            and index["semanticEquivalenceApproved"] is False
            and index["officialMappings"] == [],
            "integration authority/publication boundary violated")
    # The overlay must be validated from its source relations, not merely
    # counted or checked for pinned inputs.
    validator_path = ROOT / "scripts/validate_c02_navigation_overlay.py"
    require(validator_path.is_file(), "missing overlay validator")
    spec = importlib.util.spec_from_file_location("c02_overlay_validation", validator_path)
    require(spec is not None and spec.loader is not None, "invalid overlay validator")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    overlay_result = module.check(ROOT)
    require(overlay_result.get("status") == "PASS_SCOPED",
            "C02 overlay semantic navigation failed: "
            + ", ".join(overlay_result.get("issues", [])))
    require(index["validationStatus"] == "NOT_RUN_NEW_INTEGRATION",
            "historical validation status must not be promoted by this script")
    print(f"PASS_SCOPED: {len(packages)} packages, "
          f"{len({p['programmeId'] for p in packages})} programmes, "
          f"{total_entities} entities / {total_relations} relations; "
          f"C02 {len(c02_ids)}/{len(c02['relations'])}; "
          "local references and non-publication guards")
    print("CHECKED: C02 overlay reverse navigation, source pins, and HOLD boundary")
    print("NOT_CHECKED: source asset SHA, locator, relation typing, "
          "JSON Schema, RDF/SHACL, full-repository IDs, CI")


if __name__ == "__main__":
    try:
        main()
    except (AssertionError, KeyError, TypeError, ValueError, OSError) as exc:
        print("FAIL:", exc, file=sys.stderr)
        sys.exit(1)
