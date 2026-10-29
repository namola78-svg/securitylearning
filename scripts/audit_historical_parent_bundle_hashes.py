#!/usr/bin/env python3
"""Read-only historical parent-hash inventory; no canonical or rights approval."""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys

PIN145 = "5818411334ca541498dbd9f950df77df3c65cad7"
CHAPTERS = ("c14", "c13", "c09-a", "c09-b", "c12", "c03",
            "c15", "c16", "c11", "c08", "c02", "c10")
FOREIGN_ID = "editorial:objective:6085299c-5ff2-5dd2-9673-54732001031c"
PARENTS = {
    "685065be89fb2bea44feba8447ad62a41cb8b678252387ffb2b8825eb46a5bd1": 43,
    "8d52bce241d5aabe61aee0400b6d6feb03d9bf52ce591bad2a0496524c723082": 33,
    "8f6d61a0ccb5696d76fe8741a47c1375a354ac4d8224b236c0b58058efbf5a74": 34,
    "928e56a0ccac334f698eda773e38bd02e46d41c03265a3427829baa48105839e": 2,
    "9f6d42c464af58c5719d57fea4d4d2c46036d3f040692a2938bfd4305e0ad39f": 1,
    "a4b572f1d142cb24e12241eb42f5cd56af7b0df265524ca027daca65b1d4ac91": 32,
    "e5ba7ccaacb78b43f7897ffc3ffe6aa4b5c0666d4cdfe686c0f6ddb3967f2ee9": 34,
}
SHA256 = re.compile(r"[0-9a-f]{64}\Z")


def require(ok, code):
    if not ok:
        raise ValueError(code)


def canonical_json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def strict_json(blob):
    def pairs(items):
        result = {}
        for name, value in items:
            require(name not in result, "DUPLICATE_JSON_KEY:" + name)
            result[name] = value
        return result
    return json.loads(blob.decode("utf-8"), object_pairs_hook=pairs,
                      parse_constant=lambda x: (_ for _ in ()).throw(
                          ValueError("NON_FINITE_JSON:" + x)))


class BundleParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.active = False
        self.fragments = []
        self.bundles = []

    def handle_starttag(self, tag, attrs):
        if tag == "script" and dict(attrs).get("id") == "editorial-learning-bundle":
            require(not self.active and not self.bundles, "DUPLICATE_SCRIPT_BUNDLE")
            self.active = True
            self.fragments = []

    def handle_data(self, data):
        if self.active:
            self.fragments.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self.active:
            self.bundles.append("".join(self.fragments))
            self.active = False


def inspect_bundle(path):
    blob = path.read_bytes()
    parser = BundleParser()
    parser.feed(blob.decode("utf-8"))
    parser.close()
    require(len(parser.bundles) == 1 and not parser.active,
            "EMBEDDED_BUNDLE_NOT_UNIQUE")
    text = parser.bundles[0]
    parsed = strict_json(text.encode("utf-8"))
    require(isinstance(parsed, dict) and isinstance(parsed.get("contentRevision"), str)
            and parsed["contentRevision"], "REVISION_MISSING")
    revs, node = [], parsed.get("audit")
    for _ in range(150):
        if not isinstance(node, dict):
            break
        if isinstance(node.get("revision"), str):
            revs.append(node["revision"])
        node = node.get("previousRevisionAudit")
    else:
        raise ValueError("REVISION_AUDIT_CHAIN_TOO_DEEP")
    return {
        "filename": path.name,
        "bytes": len(blob),
        "htmlSha256": sha256(blob).hexdigest(),
        "embeddedTextSha256": sha256(text.encode("utf-8")).hexdigest(),
        "embeddedCanonicalJsonSha256": sha256(canonical_json(parsed)).hexdigest(),
        "embeddedRevision": parsed["contentRevision"],
        "auditHistoryRevisionCount": len(revs),
        "auditHistoryRevisions": revs,
        "containsHistoricalRevisionBytesProven": False,
    }


def inventory(lineage):
    require(lineage.get("status") == "PASS_SCOPED_LINEAGE_NOT_CANONICAL"
            and lineage.get("sourceHead") == PIN145,
            "LINEAGE_STATUS_OR_PIN_MISMATCH")
    require(lineage.get("counts") == {
        "before": 382, "after": 562, "added": 180,
        "removed": 0, "changedShared": 12,
    }, "LINEAGE_COUNTS_DRIFT")
    require(lineage.get("provenanceClasses") == {
        "ORIGINAL_EDITORIAL_EXPANSION": 179,
        "CROSS_LIBRARY_SOURCE_REFERENCE": 1,
    }, "PROVENANCE_CLASS_DRIFT")
    chapters = lineage.get("chapters")
    require(isinstance(chapters, list) and
            tuple(x["chapter"] for x in chapters) == CHAPTERS,
            "CHAPTER_SCOPE_OR_ORDER_DRIFT")
    by_hash, by_chapter = Counter(), defaultdict(Counter)
    id_to_chapters = defaultdict(list)
    foreign = []
    for chapter in chapters:
        name = chapter["chapter"]
        entries = chapter.get("addedEntities")
        require(isinstance(entries, list) and
                len(entries) == chapter["counts"]["added"],
                "CHAPTER_ADD_COUNT_DRIFT:" + name)
        seen_local = set()
        for item in entries:
            uid = item["id"]
            require(uid not in seen_local, "DUPLICATE_ADDED_ID_IN_CHAPTER:" + uid)
            seen_local.add(uid)
            id_to_chapters[uid].append(name)
            prov = item.get("provenance")
            require(isinstance(prov, dict), "MISSING_PROVENANCE:" + uid)
            kind = prov.get("kind")
            if kind == "ORIGINAL_EDITORIAL_EXPANSION":
                h = prov.get("parentBundleHashDeclaredOnly")
                require(isinstance(h, str) and SHA256.fullmatch(h),
                        "MALFORMED_PARENT_HASH:" + uid)
                require(prov.get("origin") ==
                        "SHAPE_VERIFIED_EXTERNAL_PARENT_BYTES_NOT_VERIFIED",
                        "FALSE_PARENT_VERIFICATION_CLAIM:" + uid)
                by_hash[h] += 1
                by_chapter[name][h] += 1
            else:
                require(kind == "CROSS_LIBRARY_SOURCE_REFERENCE" and
                        name == "c03" and uid == FOREIGN_ID and
                        prov.get("origin") ==
                        "STRUCTURE_VERIFIED_EXTERNAL_LIBRARY_BYTES_NOT_VERIFIED",
                        "UNKNOWN_FOREIGN_SOURCE:" + uid)
                foreign.append(uid)
    reused = {uid: names for uid, names in id_to_chapters.items()
              if len(names) > 1}
    require(lineage.get("distinctAddedIds") == len(id_to_chapters) and
            lineage.get("crossChapterNewIdReuses") == reused,
            "CROSS_CHAPTER_REUSE_REPORT_DRIFT")
    require(dict(by_hash) == PARENTS and len(foreign) == 1 and
            sum(by_hash.values()) == 179,
            "HASH_GROUP_DISTRIBUTION_DRIFT")
    return by_hash, by_chapter


def audit(lineage, bundle_paths):
    hashes, chapters = inventory(lineage)
    observed = [inspect_bundle(p) for p in bundle_paths]
    digest_fields = ("htmlSha256", "embeddedTextSha256",
                     "embeddedCanonicalJsonSha256")
    groups = []
    for digest in sorted(hashes):
        candidate_matches = [
            {"filename": bundle["filename"], "method": field,
             "contentRevision": bundle["embeddedRevision"]}
            for bundle in observed for field in digest_fields
            if bundle[field] == digest
        ]
        groups.append({
            "declaredParentBundleSha256": digest,
            "addedEntityOccurrences": hashes[digest],
            "chapters": {name: cc[digest] for name, cc in chapters.items()
                         if digest in cc},
            "digestMatchCandidates": candidate_matches,
            "historicalParentBytesVerified": False,
            "decision": ("DIGEST_MATCH_CANDIDATE_LINEAGE_UNPROVEN"
                         if candidate_matches else
                         "HISTORICAL_PARENT_BYTES_NOT_VERIFIED"),
        })
    return {
        "status": "PASS_SCOPED_PARENT_INVENTORY_EXTERNAL_BYTES_HOLD",
        "sourceHead": PIN145,
        "scope": "7_DECLARED_DIGESTS_179_ADDED_ENTITY_OCCURRENCES",
        "declaredParentGroups": 7,
        "addedExpansionOccurrences": 179,
        "historicalParentGroupsVerified": 0,
        "historicalParentGroupsUnverified": 7,
        "observedBundles": observed,
        "groups": groups,
        "parentDigestSerializationContract": "NOT_ESTABLISHED",
        "rightsStatus": "UNKNOWN",
        "canonicalApproval": "HOLD",
        "publicationDecision": "HOLD",
        "publishable": False,
        "limits": [
            "Text occurrences of digest strings inside a newer HTML are not source hash proof.",
            "Previous-revision audit metadata does not supply old revision bytes.",
            "Raw HTML, script raw text and canonical embedded JSON use distinct digests.",
            "A matching digest candidate does not establish authenticated source version lineage.",
            "Rights, official source approval and Canonical Authority remain separate.",
        ],
    }


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--lineage", required=True, type=Path)
    parser.add_argument("--bundle", action="append", default=[], type=Path)
    parser.add_argument("--check-only", action="store_true")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    try:
        source = args.lineage.resolve(strict=True)
        original = source.read_bytes()
        lineage = strict_json(original)
        bundles = [p.resolve(strict=True) for p in args.bundle]
        require(len(bundles) <= 32 and len(set(bundles)) == len(bundles),
                "BUNDLE_SET_INVALID")
        report = audit(lineage, bundles)
        report["lineageEvidenceSha256"] = sha256(original).hexdigest()
        if args.check_only:
            print(json.dumps({
                "status": "CHECK_ONLY_READY",
                "declaredParentGroups": report["declaredParentGroups"],
                "addedExpansionOccurrences": report["addedExpansionOccurrences"],
                "historicalParentGroupsVerified": 0,
                "observedBundleCount": len(bundles),
            }, ensure_ascii=False))
            return 0
        require(args.out is not None, "OUTPUT_REQUIRED")
        dest = args.out.resolve()
        require(not dest.exists() and not dest.is_relative_to(source.parent)
                and not any(dest.is_relative_to(p.parent) for p in bundles),
                "UNSAFE_OR_EXISTING_OUTPUT")
        dest.mkdir(parents=True)
        report["recordedAt"] = datetime.now(timezone.utc).isoformat()
        (dest / "historical-parent-hash-inventory.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")
        rows = ["# 과거 Bundle 해시 선언 7종 / 확장 179건", "",
                "해시의 실물 과거 바이트 검증은 0/7입니다.", "",
                "| SHA-256 | 추가 발생 건수 | 단원 | 상태 |",
                "|---|---:|---|---|"]
        for group in report["groups"]:
            rows.append("| " + group["declaredParentBundleSha256"] + " | "
                        + str(group["addedEntityOccurrences"]) + " | "
                        + ", ".join(sorted(group["chapters"])) + " | "
                        + group["decision"] + " |")
        rows += ["", "Canonical Authority / rights / publication remain HOLD.", ""]
        (dest / "historical-parent-hash-inventory.ko.md").write_text(
            "\n".join(rows), encoding="utf-8")
        print(json.dumps({
            "status": report["status"], "declaredParentGroups": 7,
            "addedExpansionOccurrences": 179,
            "historicalParentGroupsVerified": 0, "output": str(dest),
        }, ensure_ascii=False))
        return 0
    except Exception as e:
        print(json.dumps({"status": "HOLD",
                          "error": type(e).__name__ + ": " + str(e)},
                         ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
