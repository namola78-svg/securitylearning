"""Read-only inventory of historical HTML *candidates*, never source authentication.

Only v47 has a known, independently checked raw SHA-256. No earlier raw hash
may be inferred from snapshots, file names or a claimed contentRevision.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import sys
from zipfile import BadZipFile, ZipFile

FORMAT = "SecurityLearning.EditorialLearningBundle"
SCRIPT_ID = "editorial-learning-bundle"
HISTORICAL = frozenset(range(7, 16))
MAX_HTML = 24 * 1024 * 1024
MAX_ZIP = 100 * 1024 * 1024
MAX_SCAN = 15000
MAX_ENTRIES = 2000
MAX_ZIP_UNCOMPRESSED = 128 * 1024 * 1024
V47_SHA = "dee7c40b6e467103de6152ad33a4e63eeb55e21eb625fb0199dddf990bc79c47"


class Embedded(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.active = False
        self.value = []
        self.count = 0

    def handle_starttag(self, tag, attrs):
        if tag == "script":
            attrs = dict(attrs)
            if attrs.get("id") == SCRIPT_ID and attrs.get("type", "").lower() == "application/json":
                self.count += 1
                self.active = True

    def handle_data(self, data):
        if self.active:
            self.value.append(data)

    def handle_endtag(self, tag):
        if tag == "script":
            self.active = False


def strict(raw):
    def reject_duplicates(pairs):
        item = {}
        for key, value in pairs:
            if key in item:
                raise ValueError("DUPLICATE_JSON_KEY")
            item[key] = value
        return item
    return json.loads(raw, object_pairs_hook=reject_duplicates,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError("NONFINITE_JSON")))


def examine(raw):
    """A declared revision is not a proof of historical raw source authenticity."""
    if len(raw) > MAX_HTML:
        raise ValueError("HTML_TOO_LARGE")
    parser = Embedded()
    parser.feed(raw.decode("utf-8", errors="strict"))
    if parser.count != 1:
        raise ValueError("EMBEDDED_BUNDLE_NOT_UNIQUE")
    payload = strict("".join(parser.value))
    if not isinstance(payload, dict) or payload.get("format") != FORMAT:
        raise ValueError("WRONG_BUNDLE_FORMAT")
    if not isinstance(payload.get("status"), dict) or payload["status"].get("publicationDecision") != "HOLD":
        raise ValueError("PUBLICATION_HOLD_ABSENT")
    revision = payload.get("contentRevision")
    if not isinstance(revision, str):
        raise ValueError("MISSING_REVISION")
    match = re.fullmatch(r"1\.([1-9][0-9]*)-.+", revision)
    if match is None:
        raise ValueError("UNSUPPORTED_REVISION")
    version = int(match.group(1))
    digest = sha256(raw).hexdigest()
    if version == 47:
        status = "KNOWN_V47_RAW_SHA_MATCH" if digest == V47_SHA else "V47_HASH_CONFLICT"
    elif version in HISTORICAL:
        status = "UNPINNED_HISTORICAL_RAW_CANDIDATE_NOT_AUTHENTICATED"
    else:
        status = "OTHER_VERSION_NOT_HISTORICAL_TARGET"
    return {"claimedVersion": version, "claimedRevision": revision,
            "rawSha256Observed": digest, "bytes": len(raw), "status": status,
            "historicalRawAuthenticated": False,
            "rightsStatus": "UNKNOWN", "publicationDecision": "HOLD"}


def relevant(name):
    name = name.casefold()
    return name.endswith(".html") and any(word in name for word in ("securitylearning", "handbook", "integrated"))


def candidate_name(name, content_signatures=False):
    """Content mode expands HTML names only; it cannot expand input roots."""
    return name.casefold().endswith(".html") and (content_signatures or relevant(name))


def discovery_method(name):
    return "FILENAME" if relevant(name) else "CONTENT_SIGNATURE"


def has_signature(raw):
    # Quick prefilter, never an authenticity or validity verdict.
    return SCRIPT_ID.encode("ascii") in raw


def append_candidate(observations, issues, location, raw, name):
    if not has_signature(raw):
        return
    record = examine(raw)
    if record["status"] == "V47_HASH_CONFLICT":
        issues.append("KNOWN_V47_HASH_CONFLICT")
    if record["claimedVersion"] in HISTORICAL or record["claimedVersion"] == 47:
        observations.append({"localSource": location,
                             "discoveryMethod": discovery_method(name), **record})


def scan(roots, *, content_signatures=False):
    observations = []
    counts = {"filesSeen": 0, "htmlInspected": 0, "zipInspected": 0}
    issues = []
    skipped_archives = []
    for root_arg in roots:
        root = Path(root_arg)
        if not root.is_dir() or root.is_symlink():
            raise ValueError("ROOT_MISSING_OR_SYMLINK")
        for current, subdirs, names in os.walk(root, followlinks=False):
            subdirs[:] = sorted(d for d in subdirs if not (Path(current) / d).is_symlink())
            for name in sorted(names):
                counts["filesSeen"] += 1
                if counts["filesSeen"] > MAX_SCAN:
                    raise ValueError("SCAN_LIMIT_EXCEEDED")
                file = Path(current) / name
                if file.is_symlink():
                    continue
                try:
                    if candidate_name(name, content_signatures):
                        if file.stat().st_size > MAX_HTML:
                            issues.append("OVERSIZE_HTML_SKIPPED")
                            continue
                        counts["htmlInspected"] += 1
                        raw = file.read_bytes()
                        append_candidate(observations, issues, str(file), raw, name)
                    elif name.lower().endswith(".zip"):
                        compressed_bytes = file.stat().st_size
                        if compressed_bytes > MAX_ZIP:
                            issues.append("OVERSIZE_ZIP_SKIPPED")
                            skipped_archives.append({"filename": name,
                                                     "compressedBytes": compressed_bytes,
                                                     "reason": "OVERSIZE_ZIP_SKIPPED"})
                            continue
                        counts["zipInspected"] += 1
                        with ZipFile(file) as archive:
                            infos = archive.infolist()
                            if len(infos) > MAX_ENTRIES:
                                issues.append("ZIP_ENTRY_LIMIT_EXCEEDED")
                                continue
                            # Bound aggregate declared inflation, not merely each member.
                            if sum(entry.file_size for entry in infos) > MAX_ZIP_UNCOMPRESSED:
                                issues.append("ZIP_UNCOMPRESSED_LIMIT_EXCEEDED")
                                continue
                            total_read = 0
                            for entry in infos:
                                if not candidate_name(entry.filename, content_signatures) or entry.is_dir():
                                    continue
                                if entry.file_size > MAX_HTML or entry.flag_bits & 1:
                                    issues.append("ZIP_UNSAFE_ENTRY_SKIPPED")
                                    continue
                                if total_read + entry.file_size > MAX_ZIP_UNCOMPRESSED:
                                    issues.append("ZIP_UNCOMPRESSED_LIMIT_EXCEEDED")
                                    break
                                with archive.open(entry) as stream:
                                    raw = stream.read(MAX_HTML + 1)
                                total_read += len(raw)
                                if len(raw) != entry.file_size or len(raw) > MAX_HTML:
                                    issues.append("ZIP_SIZE_MISMATCH_OR_LIMIT")
                                    continue
                                counts["htmlInspected"] += 1
                                append_candidate(observations, issues,
                                                 str(file) + " :: " + entry.filename,
                                                 raw, entry.filename)
                except (ValueError, OSError, UnicodeError, BadZipFile, RuntimeError, KeyError, TypeError) as exc:
                    issues.append(type(exc).__name__ + "_CANDIDATE_NOT_VERIFIED")
    by_version = {str(v): sum(x["claimedVersion"] == v for x in observations)
                  for v in sorted(HISTORICAL)}
    return {"status": "HOLD_PARTIAL" if issues else "SCANNED_READ_ONLY",
            "scope": "LOCAL_ARCHIVE_DISCOVERY_NOT_HISTORICAL_AUTHENTICATION",
            "contentSignatureMode": content_signatures,
            "candidateCountsByVersion": by_version,
            "observations": observations, "counts": counts,
            "issues": sorted(set(issues)),
            "skippedArchives": skipped_archives,
            "historicalRawVersionsVerified": 0,
            "noFoundFileMeansGlobalAbsence": False,
            "semanticEquivalenceApproved": False,
            "rightsStatus": "UNKNOWN", "publicationDecision": "HOLD",
            "publishable": False, "canonicalWrites": 0, "learnerEvidenceWrites": 0}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", action="append", required=True, type=Path,
                        help="Existing local directory; repeated roots accepted. No default whole-disk scan.")
    parser.add_argument("--content-signatures", action="store_true",
                        help="Opt in to inspecting generic .html names within explicit roots and bounded ZIPs.")
    args = parser.parse_args(argv)
    try:
        result = scan(args.root, content_signatures=args.content_signatures)
    except Exception as exc:
        print(json.dumps({"status": "HOLD",
                          "reason": type(exc).__name__ + ": " + str(exc),
                          "rightsStatus": "UNKNOWN", "publicationDecision": "HOLD"},
                         ensure_ascii=False))
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "SCANNED_READ_ONLY" else 1


if __name__ == "__main__":
    raise SystemExit(main())
