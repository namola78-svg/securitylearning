#!/usr/bin/env python3
"""Read-only, narrow Windows POSIX-path equivalence gate for immutable editorial snapshots.

This is a supplemental validation of a fixed PR #137 source tree, NOT a claim
that original Linux CI or original Windows validators passed.  It intentionally
never edits or regenerates existing snapshots or approvals.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]
REPOSITORY_ROOTS = frozenset({"content", "scripts", "ontology", "web", ".github"})
SEVEN_ALLOWED = {
    '$["osReading"]["path"]',
    '$["sqlSequence"][0]["path"]',
    '$["sqlSequence"][1]["path"]',
    '$["workbook"]["readerPath"]',
}


def _is_known_repo_path(saved: str) -> bool:
    """Require a canonical repository-relative POSIX path; never accept traversal."""
    if not isinstance(saved, str) or "\\" in saved or any(
        control in saved for control in ("\x00", "\r", "\n")
    ):
        return False
    segments = saved.split("/")
    return len(segments) >= 2 and segments[0] in REPOSITORY_ROOTS and all(
        segment not in ("", ".", "..") for segment in segments
    )


def _allowed_path(actual: Any, saved: Any, where: str, gate: str) -> bool:
    return (
        isinstance(actual, str)
        and isinstance(saved, str)
        and "\\" in actual
        and actual.replace("\\", "/") == saved
        and _is_known_repo_path(saved)
        and (gate != "sevenPackage" or where in SEVEN_ALLOWED)
    )


def canonicalize_and_compare(actual: Any, saved: Any, where: str = "$", gate: str = "objectiveReview"):
    """Return (strictly-normalized value, permitted path differences, all other defects).

    Only exact equivalence after conversion from Windows backslashes to
    POSIX slashes in known repository-relative paths is allowed.  Changes to
    content, paths that escape a repository, missing keys, counts, rights,
    approval and publication flags are always rejected.
    """
    changes: list[str] = []
    problems: list[str] = []

    def visit(a: Any, b: Any, loc: str) -> Any:
        if type(a) is not type(b):
            problems.append(f"{loc}:TYPE")
            return a
        if isinstance(a, dict):
            normalized = {}
            for key, value in a.items():
                new_key = key
                if isinstance(key, str) and key not in b and "\\" in key:
                    possible = key.replace("\\", "/")
                    if _allowed_path(key, possible, loc + ".<key>", gate) and possible in b:
                        new_key = possible
                        changes.append(loc + ".<key>")
                if new_key in normalized:
                    problems.append(f"{loc}:KEY_COLLISION")
                elif new_key not in b:
                    problems.append(f"{loc}:UNEXPECTED_KEY:{new_key!s}")
                    normalized[new_key] = value
                else:
                    normalized[new_key] = visit(value, b[new_key], loc + "[" + json.dumps(new_key, ensure_ascii=False) + "]")
            for key in b:
                if key not in normalized:
                    problems.append(f"{loc}:MISSING_KEY:{key!s}")
            return normalized
        if isinstance(a, list):
            if len(a) != len(b):
                problems.append(f"{loc}:LIST_LENGTH:{len(a)}!={len(b)}")
            return [visit(item, b[index], loc + f"[{index}]") if index < len(b) else item
                    for index, item in enumerate(a)]
        if a == b:
            return a
        if _allowed_path(a, b, loc, gate):
            changes.append(loc)
            return b
        problems.append(f"{loc}:CONTENT_MISMATCH")
        return a

    normalized = visit(actual, saved, where)
    return normalized, changes, problems


def check_one(root: Path, gate: str, generated: Any, saved_json: Path,
              renderer: Callable[[Any], str], saved_markdown: Path) -> dict[str, Any]:
    saved = json.loads(saved_json.read_text(encoding="utf-8"))
    normalized, paths, problems = canonicalize_and_compare(generated, saved, gate=gate)
    json_match = normalized == saved
    markdown_match = renderer(normalized) == saved_markdown.read_text(encoding="utf-8")
    status = "PASS_PATH_EQUIVALENCE_ONLY" if json_match and markdown_match and not problems else "FAIL"
    return {
        "status": status,
        "source": str(saved_json.relative_to(root)).replace("\\", "/"),
        "pathSeparatorOnlyDifferences": len(paths),
        "nonPathDifferences": len(problems),
        "exactJSONAfterNormalization": json_match,
        "exactMarkdownAfterNormalization": markdown_match,
        "pathLocationsPreview": paths[:12],
        "nonPathProblemsPreview": problems[:30],
    }


def run(root: Path) -> dict[str, Any]:
    root = root.resolve()
    if not (root / "scripts" / "editorial_review_handoff.py").is_file():
        raise FileNotFoundError("Not a SecurityLearning source root")
    sys.path.insert(0, str(root / "scripts"))
    import editorial_review_handoff as objective
    import security_annotation_review as security
    import seven_package_companion_integration as seven

    tasks = {
        "objectiveReview": lambda: check_one(
            root, "objectiveReview", objective.build_packet(root),
            root / "content/validation/review/objective-variants.json",
            objective.render_markdown,
            root / "content/validation/review/OBJECTIVE_VARIANT_REVIEW_20261025.md"),
        "securityReview": lambda: check_one(
            root, "securityReview", security.build(root),
            root / "content/validation/review/security-annotations.json",
            security.render,
            root / "content/validation/review/security-annotations.md"),
        "sevenPackage": lambda: check_one(
            root, "sevenPackage", seven.model(root),
            root / "content/integrations/seven-package-companions-20261026/index.json",
            seven.render,
            root / "content/integrations/seven-package-companions-20261026/README.ko.md"),
    }
    checks = {}
    for name, callback in tasks.items():
        try:
            checks[name] = callback()
        except Exception as error:
            checks[name] = {"status": "ERROR", "errorType": type(error).__name__, "detail": str(error)}
    passed = all(value.get("status") == "PASS_PATH_EQUIVALENCE_ONLY" for value in checks.values())
    return {
        "status": "PASS_SCOPED_WINDOWS_PORTABILITY" if passed else "FAIL_SCOPED_WINDOWS_PORTABILITY",
        "scope": "READ_ONLY_PATH_SERIALIZATION_PARITY_NOT_ORIGINAL_VALIDATOR_PASS",
        "checks": checks,
        "originalValidatorsModified": False,
        "sourcePinsModified": False,
        "remoteCI": "NOT_RUN",
        "canonicalApproval": "HOLD",
        "rightsStatus": "UNKNOWN",
        "publicationDecision": "HOLD",
        "publishable": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        report = run(args.root)
    except Exception as error:
        report = {"status": "ERROR", "errorType": type(error).__name__, "detail": str(error),
                  "remoteCI": "NOT_RUN", "publishable": False}
    encoded = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
    print(encoded)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(encoded, encoding="utf-8")
    return 0 if report["status"] == "PASS_SCOPED_WINDOWS_PORTABILITY" else 1


if __name__ == "__main__":
    raise SystemExit(main())
