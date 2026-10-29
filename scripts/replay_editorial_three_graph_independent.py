#!/usr/bin/env python3
"""Independently regenerate the pinned #141/#145 evidence before running #150.

Only temporary, detached source checkouts; no reuse of previous evidence.
No Canonical Authority, publication, database, merge or deployment writes.
"""
from __future__ import annotations

import argparse
import hashlib
from importlib.metadata import version, PackageNotFoundError
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

P141 = "a235fecd4ae3bdef25bc8a4300f33ba0663e8db5"
P145 = "5818411334ca541498dbd9f950df77df3c65cad7"
REPO = "https://github.com/namola78-svg/securitylearning.git"
AUDITOR = Path(__file__).resolve().with_name("audit_editorial_three_graph_candidate.py")
REQUIRED = {"rdflib": "7.1.4", "pyshacl": "0.30.1", "jsonschema": "4.25.1"}


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def run(args, *, cwd=None, capture=False):
    result = subprocess.run(
        [str(a) for a in args], cwd=cwd, check=False,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        encoding="utf-8", errors="replace",
    )
    if result.returncode:
        raise RuntimeError(
            "COMMAND_FAILED:" + " ".join(str(a) for a in args) +
            ":exit=" + str(result.returncode) +
            ":stderr=" + result.stderr[-3000:] + ":stdout=" + result.stdout[-1500:]
        )
    return result.stdout if capture else None


def check_environment():
    require(sys.version_info[:2] == (3, 12), "PYTHON_3_12_REQUIRED")
    require(shutil.which("git") is not None, "GIT_NOT_FOUND")
    for name, expected in REQUIRED.items():
        try:
            actual = version(name)
        except PackageNotFoundError as exc:
            raise RuntimeError("DEPENDENCY_MISSING:" + name) from exc
        require(actual == expected, "ENGINE_VERSION_DRIFT:" + name + ":" + actual)
    require(AUDITOR.is_file(), "AUDITOR_MISSING")


def checkout(dest, sha):
    # Detached clone. Git settings prevent Windows autocrlf from rewriting
    # historical content that is checked by raw byte digest.
    run(["git", "clone", "--quiet", "--no-checkout", REPO, dest])
    run(["git", "-C", dest, "config", "core.autocrlf", "false"])
    run(["git", "-C", dest, "config", "core.eol", "lf"])
    run(["git", "-C", dest, "checkout", "--quiet", "--detach", sha])
    actual = run(["git", "-C", dest, "rev-parse", "HEAD"], capture=True).strip()
    require(actual == sha, "PINNED_HEAD_MISMATCH:" + actual)
    require(not run(["git", "-C", dest, "status", "--porcelain",
                     "--untracked-files=no"], capture=True).strip(),
            "PINNED_TRACKED_FILES_DIRTY")


def evidence_check(folder, name, expected_fields):
    path = folder / name
    require(path.is_file(), "EVIDENCE_MISSING:" + str(path))
    result = json.loads(path.read_text(encoding="utf-8"))
    require(result.get("status") == "PASS_SCOPED", "GENERATOR_NOT_PASS:" + name)
    require(result.get("exitCode") == 0, "GENERATOR_EXIT_NOT_ZERO:" + name)
    for field, value in expected_fields.items():
        require(result.get(field) == value, "GENERATOR_METADATA_DRIFT:" + field)
    return result


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True,
                   help="A new result directory outside the repository")
    a = p.parse_args()
    out = a.out.resolve()
    repo_root = AUDITOR.parent.parent.resolve()
    require(not out.exists(), "OUTPUT_ALREADY_EXISTS")
    require(not out.is_relative_to(repo_root), "OUTPUT_INSIDE_REPOSITORY")
    # No artifacts of any past run are accepted as command input.
    record = {"status": "FAIL", "stages": {"environment": "NOT_RUN",
              "checkout": "NOT_RUN", "pr141Evidence": "NOT_RUN",
              "pr145Evidence": "NOT_RUN", "audit": "NOT_RUN"},
              "pinnedHeads": {"pr141": P141, "pr145": P145},
              "canonicalApproval": "HOLD", "rightsStatus": "UNKNOWN",
              "publicationDecision": "HOLD", "publishable": False,
              "canonicalWrites": 0, "learnerEvidenceWrites": 0}
    out.mkdir(parents=True)
    try:
        check_environment()
        record["stages"]["environment"] = "PASS"
        with tempfile.TemporaryDirectory(prefix="securitylearning-independent-replay-") as tmp:
            temp = Path(tmp)
            root141, root145 = temp / "pr141", temp / "pr145"
            checkout(root141, P141)
            checkout(root145, P145)
            record["stages"]["checkout"] = "PASS"
            evidence141, evidence145 = temp / "evidence141", temp / "evidence145"
            run([sys.executable, root141 / "scripts/editorial_rdf_combined.py",
                 "--output", evidence141], cwd=root141)
            prior141 = evidence_check(evidence141, "combined-validation.json",
                                      {"status": "PASS_SCOPED"})
            require(prior141.get("graphs", {}).get("namedGraphCount") == 2,
                    "PR141_GRAPH_COUNT_DRIFT")
            record["stages"]["pr141Evidence"] = "PASS"
            run([sys.executable, root145 / "scripts/validate_c02_standards.py",
                 "--root", root145, "--output", evidence145], cwd=root145)
            prior145 = evidence_check(evidence145, "result.json",
                                      {"sourceHead": "4265c5da4e536553b02feec81618cec5e65c513a"})
            require(prior145.get("stages", {}).get("sourceHashes") == "PASS"
                    and prior145.get("stages", {}).get("shacl") == "PASS",
                    "C02_SOURCE_OR_SHACL_NOT_PASS")
            record["stages"]["pr145Evidence"] = "PASS"
            audit_out = out / "audit"
            run([sys.executable, AUDITOR, "--pr141-root", root141,
                 "--pr145-root", root145, "--pr141-evidence", evidence141,
                 "--c02-evidence", evidence145, "--out", audit_out])
            summary = json.loads((audit_out / "summary.json").read_text(encoding="utf-8"))
            require(summary["status"] == "PASS_SCOPED_NOT_CANONICAL",
                    "INDEPENDENT_AUDIT_NOT_PASS")
            require(summary["stages"] == {"sourcePreflight": "PASS",
                    "idAudit": "PASS_SCOPED", "threeGraphSHACL": "PASS_SCOPED"},
                    "AUDIT_STAGE_DRIFT")
            record["stages"]["audit"] = "PASS_SCOPED"
            record["status"] = "PASS_SCOPED_NOT_CANONICAL"
            record["evidenceSha256"] = {
                "pr141": hashlib.sha256((evidence141 / "combined.nq").read_bytes()).hexdigest(),
                "pr145": hashlib.sha256((evidence145 / "projection.nq").read_bytes()).hexdigest()}
            record["auditSummary"] = summary
    except Exception as exc:
        record["error"] = type(exc).__name__ + ": " + str(exc)
    (out / "independent-replay.json").write_text(
        json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": record["status"], "stages": record["stages"],
                      "error": record.get("error")}, ensure_ascii=False))
    return 0 if record["status"] == "PASS_SCOPED_NOT_CANONICAL" else 1


if __name__ == "__main__":
    raise SystemExit(main())
