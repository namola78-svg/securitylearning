"""Bind independent runner evidence to the approved, separately checked out subject."""
import hashlib
import importlib.metadata
import json
import pathlib
import platform
import stat
import subprocess
import sys
import sysconfig
from collections import Counter

HERE = pathlib.Path(__file__).resolve().parent
SUBJECT = HERE / "repo"


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def sha(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def git(*args):
    return subprocess.check_output(
        ["git", "--no-optional-locks", "-c", "core.fsmonitor=false", "-C", str(SUBJECT), *args]
    )



SYNTHETIC_EXPECTATIONS = {
    "normal-module": "VALIDATED",
    "normal-practice": "VALIDATED",
    "normal-snapshot": "VALIDATED",
    "tampered-type": "SCHEMA_TYPE_REJECTED",
    "tampered-bytes": "INPUT_HASH_REJECTED",
    "missing-document": "INVENTORY_REJECTED",
    "missing-property": "SCHEMA_REQUIRED_REJECTED",
    "external-reference": "RETRIEVAL_DENIED",
}


class InputGuardError(RuntimeError):
    pass


def verify_document_inventory(docs):
    if (len(docs) != 55 or len({row["path"] for row in docs}) != 55 or
            Counter(row["kind"] for row in docs) != {"module": 17, "practice": 17, "snapshot": 21}):
        raise InputGuardError("DOCUMENT_INVENTORY_MISMATCH")


def verify_document_bytes(row, raw):
    if hashlib.sha256(raw).hexdigest() != row["sha256"]:
        raise InputGuardError("DOCUMENT_HASH_MISMATCH")


def verify_checkout(inputs):
    head, tree, parents = git("show", "-s", "--format=%H%n%T%n%P", "HEAD").decode().splitlines()
    require((head, tree, parents.split()) == (inputs["head"], inputs["tree"], inputs["parents"]),
            "Subject HEAD, tree or parents differ")
    entries = {}
    for line in git("ls-tree", "-r", "-z", "HEAD").split(b"\0"):
        if line:
            entry, name = line.split(b"\t", 1)
            mode, kind, blob = entry.decode().split()
            require(kind == "blob", "Unexpected non-blob entry")
            entries[name.decode()] = (mode, blob)
    require(len(entries) == len(inputs["tracked"]) == 401 and
            set(entries) == {row["path"] for row in inputs["tracked"]}, "Subject inventory differs")
    for row in inputs["tracked"]:
        path = SUBJECT / row["path"]
        require(path.resolve().is_relative_to(SUBJECT.resolve()), "Subject path escaped")
        raw = path.read_bytes()
        blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        mode = "100755" if path.stat().st_mode & stat.S_IXUSR else "100644"
        require(not path.is_symlink() and len(raw) == row["bytes"] and
                hashlib.sha256(raw).hexdigest() == row["sha256"] and
                entries[row["path"]] == (mode, blob) == (row["mode"], row["blob"]),
                f"Subject file differs: {row['path']}")
    require(not git("status", "--porcelain=v1", "--untracked-files=all"), "Subject is dirty")
    require(sha(HERE / "full_schema_check.py") == inputs["checkerSha256"], "Checker hash differs")
    require(sha(SUBJECT / inputs["schema"]["path"]) == inputs["schema"]["sha256"], "Schema hash differs")
    docs = inputs["documents"]
    verify_document_inventory(docs)
    for row in docs:
        verify_document_bytes(row, (SUBJECT / row["path"]).read_bytes())
    return {"head": head, "tree": tree, "parents": parents.split(), "subjectPaths": len(entries),
            "indexSha256": sha(SUBJECT / ".git/index"), "schemaSha256": inputs["schema"]["sha256"],
            "checkerSha256": inputs["checkerSha256"], "inputsSha256": sha(HERE / "INPUT_MANIFEST.json")}


def verify_wheels():
    require(platform.system() == "Linux" and platform.machine() == "x86_64" and
            platform.python_implementation() == "CPython" and sys.version_info[:3] == (3, 14, 5) and
            not sysconfig.get_config_var("Py_GIL_DISABLED"), "Unapproved interpreter or ABI")
    manifest = read(HERE / "WHEEL_MANIFEST.json")
    require(manifest["status"] == "VERIFIED_APPROVED_WHEELHOUSE", "Wheelhouse preparation incomplete")
    wheels = HERE / "wheelhouse"
    require({p.name for p in wheels.iterdir()} == {r["file"] for r in manifest["wheels"]}, "Wheelhouse inventory differs")
    for row in manifest["wheels"]:
        p = wheels / row["file"]
        require(p.is_file() and not p.is_symlink() and sha(p) == row["sha256"], "Wheel hash differs")
    print(json.dumps({"python": sys.version, "libc": platform.libc_ver(),
                      "requirementsSha256": sha(HERE / "requirements.lock"), "wheels": manifest["wheels"]}))



def verify_controls(inputs, evidence):
    path = evidence / "synthetic.stdout.json"
    results = read(path)
    require(results["status"] == "PASS" and results["engine"] == "jsonschema" and
            results["version"] == "4.25.1" and results["draft"] == "https://json-schema.org/draft/2020-12/schema" and
            results["schemaSha256"] == inputs["schema"]["sha256"] and
            results["inputsSha256"] == sha(HERE / "INPUT_MANIFEST.json"), "Synthetic result identity differs")
    controls = results["controls"]
    require(len(controls) == len(SYNTHETIC_EXPECTATIONS) and
            {row["id"]: row["observation"] for row in controls} == SYNTHETIC_EXPECTATIONS and
            all(row["status"] == "PASS" and isinstance(row["details"], dict) and row["details"]
                for row in controls), "Synthetic controls incomplete or failed")
    return {"count": len(controls), "sha256": sha(path), "ids": sorted(SYNTHETIC_EXPECTATIONS)}


def verify_result(inputs, evidence):
    before = read(evidence / "subject-before.json")
    after = verify_checkout(inputs)
    require(before == after, "Subject identity, source or index changed")
    report = read(evidence / "schema.stdout.json")
    expected = sorted((r["path"], r["kind"], r["sha256"]) for r in inputs["documents"])
    actual = sorted((r["path"], r["kind"], r["sha256"]) for r in report["records"])
    require(actual == expected and all(r["errors"] == 0 for r in report["records"]), "Document result mismatch")
    require(report["schemaSha256"] == inputs["schema"]["sha256"] and report["engine"] == "jsonschema" and
            report["version"] == "4.25.1" and report["networkRetrieval"] == "DENIED" and
            report["status"] == "PASS" and not report["errors"], "Full schema verification failed")
    controls = verify_controls(inputs, evidence)
    installed = []
    for row in read(HERE / "WHEEL_MANIFEST.json")["wheels"]:
        dist = importlib.metadata.distribution(row["name"])
        require(dist.version == row["version"], "Installed package version differs")
        records = {str(p): sha(dist.locate_file(p)) for p in dist.files or []
                   if dist.locate_file(p).is_file() and "__pycache__" not in p.parts}
        require(bool(records), "No installed files recorded")
        installed.append({"name": row["name"], "version": dist.version, "installedFiles": records})
    print(json.dumps({"result": "PASS", "subject": after, "documents": len(actual),
                      "syntheticControls": controls, "dependencies": installed}))


if __name__ == "__main__":
    inputs = read(HERE / "INPUT_MANIFEST.json")
    mode = sys.argv[1]
    if mode == "checkout":
        print(json.dumps(verify_checkout(inputs)))
    elif mode == "wheels":
        verify_wheels()
    elif mode == "result":
        verify_result(inputs, pathlib.Path(sys.argv[2]))
    else:
        raise SystemExit("Unknown audit mode")
