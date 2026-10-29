#!/usr/bin/env python3
"""Verify supplied original HTML source bytes without granting semantic authority.

The four source files are supplied by their owner, OUTSIDE this git repository.
The verifier never downloads source files or writes canonical/evidence records.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = Path("ontology/original-source-v1/manifest.json")
SHA = re.compile(r"^[0-9a-f]{64}$")


def require(ok, code):
    if not ok:
        raise ValueError(code)


def unique_pairs(pairs):
    result = {}
    for name, value in pairs:
        require(name not in result, "DUPLICATE_JSON_KEY:" + name)
        result[name] = value
    return result


def json_strict(data):
    return json.loads(data, object_pairs_hook=unique_pairs,
                      parse_constant=lambda token: (_ for _ in ()).throw(
                          ValueError("INVALID_JSON_CONSTANT:" + token)))


class EmbeddedJSON(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.current = None
        self.data = {}

    def handle_starttag(self, name, attrs):
        if name == "script":
            attrs = dict(attrs)
            if attrs.get("type", "").casefold() == "application/json":
                script_id = attrs.get("id")
                require(script_id is not None, "JSON_SCRIPT_ID_MISSING")
                require(script_id not in self.data, "DUPLICATE_SCRIPT_ID:" + script_id)
                self.current = script_id
                self.data[script_id] = ""

    def handle_data(self, raw):
        if self.current is not None:
            self.data[self.current] += raw

    def handle_endtag(self, name):
        if name == "script":
            self.current = None


def audit_one(entry, directory):
    name = entry["name"]
    require(Path(name).name == name and name.endswith(".html"), "INVALID_SOURCE_FILENAME")
    path = (directory / name).resolve()
    require(path.is_relative_to(directory.resolve()), "SOURCE_PATH_ESCAPE")
    raw = path.read_bytes()
    actual = sha256(raw).hexdigest()
    require(len(raw) == entry["byteLength"], "RAW_LENGTH_MISMATCH:" + name)
    require(SHA.fullmatch(entry["rawSha256"]) and actual == entry["rawSha256"],
            "ORIGINAL_RAW_SHA_MISMATCH:" + name)
    html = EmbeddedJSON()
    html.feed(raw.decode("utf-8", errors="strict"))
    require(entry["scriptId"] in html.data, "EMBEDDED_JSON_MISSING:" + name)
    parsed = json_strict(html.data[entry["scriptId"]])
    require(parsed.get("format") == entry["jsonFormat"], "EMBEDDED_JSON_FORMAT_MISMATCH:" + name)
    require(parsed.get("status", {}).get("publicationDecision") == "HOLD",
            "ORIGINAL_PUBLICATION_HOLD_MISSING:" + name)
    if "contentRevision" in entry:
        require(parsed.get("contentRevision") == entry["contentRevision"],
                "INTEGRATED_CONTENT_REVISION_MISMATCH")
    if "lessonId" in entry:
        lessons = parsed.get("lessons")
        require(isinstance(lessons, list) and len(lessons) > 0,
                "ORIGINAL_LESSONS_NOT_FOUND:" + name)
        require(lessons[0].get("lessonId") == entry["lessonId"],
                "ORIGINAL_LESSON_ID_MISSING:" + name)
    return {"name": name, "libraryFileId": entry["libraryFileId"],
            "rawSha256": actual, "bytes": len(raw),
            "scriptId": entry["scriptId"], "jsonFormat": entry["jsonFormat"],
            "provenanceCheck": "NOT_RUN_RAW_ONLY",
            "recordedRevision": entry.get("contentRevision")}


def check_repository_claim(root, entry, actual):
    source_id = entry["libraryFileId"]
    if "integratedRef" in entry:
        doc = json_strict((root / entry["integratedRef"]).read_bytes())
        stored = doc["source"]
        require(stored["libraryFileId"] == source_id,
                "INTEGRATED_SOURCE_LIBRARY_ID_MISMATCH")
        require(stored["fixedRawFileSha256"] == actual,
                "INTEGRATED_SOURCE_HASH_MISMATCH")
        require(stored["contentRevision"] == entry["contentRevision"] and
                str(stored["versionId"]) == "47", "INTEGRATED_SOURCE_VERSION_MISMATCH")
        return "FIXED_V47_RAW_BYTES_AND_REPOSITORY_RECORD_MATCH"
    doc = json_strict((root / entry["provenanceSnapshot"]).read_bytes())
    require(isinstance(doc.get("entities"), list) and doc["entities"],
            "SOURCE_SNAPSHOT_EMPTY")
    matching = [e["provenance"] for e in doc["entities"]
                if e.get("provenance", {}).get("libraryFileId") == source_id
                and e.get("provenance", {}).get("sourceAssetId") == entry["lessonId"]]
    require(matching, "SOURCE_PROVENANCE_NOT_FOUND:" + entry["name"])
    require(all(row.get("filename") == entry["name"] and
                row.get("sourceJsonPointer") == "/lessons/0" and
                row.get("readTextSha256") == actual for row in matching),
            "SOURCE_PROVENANCE_RAW_SHA_DRIFT:" + entry["name"])
    return "RAW_BYTES_MATCH_SNAPSHOT_PROVENANCE_NOT_INTEGRATED_VERSION"


def audit(root, originals, manifest, raw_only=False):
    root, originals = Path(root).resolve(), Path(originals).resolve()
    entries = manifest.get("sources", [])
    require(manifest.get("format") == "securitylearning.original-source-byte-manifest.v1",
            "INVALID_SOURCE_MANIFEST_FORMAT")
    require(len(entries) == 4 and len({x["name"] for x in entries}) == 4,
            "EXPECTED_FOUR_DISTINCT_ORIGINALS")
    results = []
    for entry in entries:
        item = audit_one(entry, originals)
        if not raw_only:
            item["provenanceCheck"] = check_repository_claim(root, entry, item["rawSha256"])
        results.append(item)
    return {"status": "PASS_SCOPED",
            "scope": "FOUR_RAW_SOURCE_FILES_AND_DECLARED_PROVENANCE",
            "originalsPresent": len(results), "rawSha256Matches": len(results),
            "repositoryProvenanceChecked": 0 if raw_only else len(results),
            "entries": results,
            "boundaries": {
                "historicalIntegratedVersionsV7ToV15": "NOT_VERIFIED",
                "entire302OriginalEntityBodies": "NOT_VERIFIED",
                "originalRawFileEquivalenceToOldSnapshots": "NOT_ASSUMED",
                "semanticEquivalenceApproved": False,
                "rightsStatus": "UNKNOWN", "canonicalAuthority": "HOLD",
                "publicationDecision": "HOLD", "publishable": False,
                "canonicalWrites": 0, "learnerEvidenceWrites": 0,
                "remoteCI": "NOT_RUN_EXTERNAL_FILES_UNAVAILABLE_IN_CI"}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--sources-dir", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, default=None)
    parser.add_argument("--raw-only", action="store_true")
    args = parser.parse_args()
    try:
        manifest_path = args.manifest or args.root / MANIFEST
        manifest = json_strict(manifest_path.read_bytes())
        result = audit(args.root, args.sources_dir, manifest, raw_only=args.raw_only)
    except Exception as exc:
        print(json.dumps({"status": "FAIL", "error": str(exc),
                          "publishable": False}, ensure_ascii=False), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
