#!/usr/bin/env python3
"""Combine independent source-identity and live validation evidence without waivers.

This is a HOLD gate, not a legacy-validator replacement. A correctly preserved
successor checkout intentionally fails the three unchanged legacy validators
because those validators require historical bytes at their current paths.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

import successor_source_contract_v3 as v3

V3_HEAD = "90c436937a76c5b93b1d87211b1330558eb3e489"
GATE_SCRIPT = "scripts/integrated_source_review_gate.py"
GATE_TEST = "tests/test_integrated_source_review_gate.py"
EXTRA_PATHS = {GATE_SCRIPT, GATE_TEST}
EDITORIAL_GATE = "scripts/editorial_validation.py"
LEGACY_ERRORS = {
    "sixPackageSQL": (
        "scripts/six_package_sql_integration.py",
        "PRESERVED_INPUT_CHANGED:scripts/editorial_review_handoff.py",
    ),
    "sevenPackageCompanions": (
        "scripts/seven_package_companion_integration.py",
        "PRESERVED_SOURCE_CHANGED:scripts/editorial_review_handoff.py",
    ),
    "schedulingNavigation": (
        "scripts/scheduling_navigation_integration.py",
        "SOURCE_CHANGED:scripts/editorial_review_handoff.py",
    ),
}
EDITORIAL_REQUIRED = {
    "editorial", "fullSchema", "objectiveReview", "securityReview", "inputStability",
}


def require(condition: bool, code: str) -> None:
    if not condition:
        raise ValueError(code)


def git(root: Path, *args: str) -> bytes:
    return v3.git(root, *args)


def preflight(candidate: Path, source: Path) -> tuple[str, str]:
    candidate, source = candidate.resolve(strict=True), source.resolve(strict=True)
    require(candidate != source, "SOURCE_AND_CANDIDATE_MUST_BE_DISTINCT")
    require(git(source, "rev-parse", "HEAD").decode("ascii").strip() == V3_HEAD,
            "SOURCE_V3_HEAD_MISMATCH")
    for root in (candidate, source):
        reported = git(root, "rev-parse", "--show-toplevel").decode("utf-8").strip()
        require(Path(reported).resolve() == root, "NOT_EXACT_CHECKOUT_ROOT")
        require(not git(root, "status", "--porcelain", "--untracked-files=all").strip(),
                "UNCLEAN_CHECKOUT:" + root.name)
    require(git(candidate, "merge-base", "--is-ancestor", V3_HEAD, "HEAD") == b"",
            "CANDIDATE_NOT_DESCENDANT")
    diff = {name.decode("utf-8") for name in git(
        candidate, "diff", "--name-only", "--no-renames", "-z", V3_HEAD, "HEAD"
    ).split(b"\0") if name}
    require(diff == EXTRA_PATHS, "UNEXPECTED_INTEGRATION_GATE_FILE_DELTA:" + repr(sorted(diff)))
    return (git(source, "rev-parse", "HEAD").decode("ascii").strip(),
            git(candidate, "rev-parse", "HEAD").decode("ascii").strip())


def run_existing(root: Path, script: str) -> tuple[int, dict]:
    v3.safe_path(script)
    path = root / script
    require(path.is_file() and not path.is_symlink(), "GATE_SCRIPT_NOT_REGULAR:" + script)
    env = dict(os.environ)
    env.update(PYTHONUTF8="1", PYTHONIOENCODING="utf-8",
               PYTHONDONTWRITEBYTECODE="1")
    proc = subprocess.run(
        [sys.executable, "-X", "utf8=1", "-B", str(path), "--root", str(root)],
        cwd=root, env=env, capture_output=True, text=True, encoding="utf-8",
        timeout=1200, check=False,
    )
    try:
        payload = v3.strict_json(proc.stdout.encode("utf-8"))
    except (UnicodeError, ValueError, TypeError) as exc:
        raise ValueError("INVALID_GATE_JSON:" + script + ":" + type(exc).__name__) from exc
    require(type(payload) is dict, "GATE_RESULT_NOT_OBJECT:" + script)
    return proc.returncode, payload


def classify_legacy(name: str, exit_code: int, result: dict) -> dict:
    require(name in LEGACY_ERRORS, "UNKNOWN_LEGACY_GATE")
    expected = LEGACY_ERRORS[name][1]
    # A historical pin rejection must never be reported as a successful run.
    if exit_code == 1 and result.get("status") == "FAIL" and result.get("error") == expected:
        return {"status": "BLOCKED_HISTORICAL_PIN", "exitCode": exit_code,
                "error": expected, "legacyDirectPass": False, "historicalOverride": False}
    if exit_code == 0 or result.get("status") == "PASS":
        return {"status": "UNEXPECTED_LEGACY_PASS", "exitCode": exit_code,
                "error": result.get("error"), "legacyDirectPass": False,
                "historicalOverride": False}
    return {"status": "FAIL_UNEXPECTED_LEGACY_RESULT", "exitCode": exit_code,
            "error": result.get("error"), "legacyDirectPass": False,
            "historicalOverride": False}


def classify_editorial(exit_code: int, result: dict) -> dict:
    gates = result.get("gates")
    approved = (exit_code == 0 and result.get("status") == "PASS" and
                type(gates) is dict and set(gates) == EDITORIAL_REQUIRED and
                all(type(g) is dict and g.get("required") is True and
                    g.get("status") == "PASS" for g in gates.values()) and
                result.get("publishable") is False and
                result.get("rightsStatus") == "UNKNOWN" and
                result.get("publicationDecision") == "HOLD")
    return {"status": "PASS" if approved else "FAIL",
            "exitCode": exit_code, "gates": {
                k: g.get("status") if type(g) is dict else "INVALID"
                for k, g in (gates.items() if type(gates) is dict else [])
            }, "publishable": False}


def compose(source_head: str, candidate_head: str, v3_result: dict,
            editorial: dict, legacy: dict) -> dict:
    source_ok = (
        v3_result.get("status") == "PASS_SCOPED_HISTORY_AND_SUCCESSOR_IDENTITY"
        and v3_result.get("verifiedHead") == source_head
        and v3_result.get("sourceHead") == v3.SOURCE_HEAD
        and v3_result.get("uniqueHistoricalPaths") == 1230
        and v3_result.get("uniqueSuccessorPaths") == 10
        and v3_result.get("legacyIntegrationGatesBypassed") is False
        and v3_result.get("legacyIntegrationGatesClaimedPass") is False
        and v3_result.get("supersedesHistoricalPins") is False
        and v3_result.get("publishable") is False
        and v3_result.get("canonicalApproval") == "HOLD"
        and v3_result.get("expertApproval") == "HOLD"
        and v3_result.get("officialMappingApproval") == "HOLD"
        and v3_result.get("rightsStatus") == "UNKNOWN"
        and v3_result.get("publicationDecision") == "HOLD"
        and v3_result.get("canonicalWrites") == 0
        and v3_result.get("learnerEvidenceWrites") == 0
    )
    historical = v3_result.get("historicalManifests")
    source_ok = (source_ok and type(historical) is list and
                 all(type(x) is dict for x in historical) and [
                     x.get("historicalPinsVerified") for x in historical
                 ] == [1080, 1179, 1230])
    all_blocked = set(legacy) == set(LEGACY_ERRORS) and all(
        type(v) is dict and v.get("status") == "BLOCKED_HISTORICAL_PIN"
        and v.get("historicalOverride") is False
        and v.get("legacyDirectPass") is False for v in legacy.values()
    )
    scoped_ok = (source_ok and editorial.get("status") == "PASS" and all_blocked)
    return {
        "status": "HOLD_LEGACY_DIRECT_VALIDATION" if scoped_ok else "FAIL_CLOSED",
        "scope": "COMPOSITE_OBSERVATION_NOT_RELEASE_OR_CANONICAL_APPROVAL",
        "sourceV3Head": source_head, "candidateHead": candidate_head,
        "historicalAndSuccessor": {
            "status": "PASS" if source_ok else "FAIL",
            "uniqueHistoricalPaths": v3_result.get("uniqueHistoricalPaths"),
            "uniqueSuccessorPaths": v3_result.get("uniqueSuccessorPaths"),
            "historicalManifestCounts": [1080, 1179, 1230],
        },
        "candidateEditorial": editorial, "directLegacy": legacy,
        "legacyDirectAllPass": False, "legacyGatesBypassed": False,
        "historicalPinsRewritten": False,
        "nextGate": "REQUIRES_INDEPENDENT_HISTORIC_DIRECT_RUN_OR_AUTHORIZED_SUCCESSOR_AWARE_VALIDATOR",
        "remoteCI": "NOT_ASSESSED", "productTests": "NOT_RUN",
        "canonicalApproval": "HOLD", "expertApproval": "HOLD",
        "officialMappingApproval": "HOLD", "rightsStatus": "UNKNOWN",
        "publicationDecision": "HOLD", "publishable": False,
        "canonicalWrites": 0, "learnerEvidenceWrites": 0,
    }


def run(candidate: Path, source: Path) -> dict:
    source_head, candidate_head = preflight(candidate, source)
    source_report = v3.verify_repository(source)
    editorial = classify_editorial(*run_existing(candidate, EDITORIAL_GATE))
    legacy = {name: classify_legacy(name, *run_existing(candidate, pair[0]))
              for name, pair in LEGACY_ERRORS.items()}
    # All original worktrees must be unchanged after the checks.
    require(not git(candidate, "status", "--porcelain", "--untracked-files=all").strip(),
            "CANDIDATE_MUTATED_DURING_GATE")
    require(not git(source, "status", "--porcelain", "--untracked-files=all").strip(),
            "SOURCE_MUTATED_DURING_GATE")
    return compose(source_head, candidate_head, source_report, editorial, legacy)


def save_report(report: dict, output: Path, *roots: Path) -> None:
    path = output.resolve()
    require(not path.exists(), "OUTPUT_ALREADY_EXISTS")
    for root in roots:
        root = root.resolve(strict=True)
        require(path != root and root not in path.parents, "OUTPUT_INSIDE_CHECKOUT")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8", newline="\n")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    ap.add_argument("--source-root", type=Path, required=True,
                    help="Separate pristine, exact-HEAD PR #184 checkout")
    ap.add_argument("--output", type=Path, help="Report path outside both repositories")
    args = ap.parse_args()
    try:
        report = run(args.root, args.source_root)
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as exc:
        report = {"status": "FAIL_CLOSED", "errorType": type(exc).__name__,
                  "error": str(exc), "publishable": False}
    if args.output:
        try:
            save_report(report, args.output, args.root, args.source_root)
        except (ValueError, OSError) as exc:
            print(json.dumps({"status": "FAIL_CLOSED", "error": str(exc),
                              "publishable": False}))
            return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 3 if report["status"] == "HOLD_LEGACY_DIRECT_VALIDATION" else 2


if __name__ == "__main__":
    raise SystemExit(main())
