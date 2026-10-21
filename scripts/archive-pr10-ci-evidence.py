"""Archive fixed PR #10 CI evidence without changing the original runs."""
import base64
import hashlib
import io
import json
import os
from pathlib import Path
import time
import urllib.error
import urllib.request
import zipfile

REPO = "namola78-svg/securitylearning"
API = "https://api.github.com/repos/" + REPO
OUT = Path("ci-evidence-archive")
SOURCE_PATHS = [
    ".github/workflows/pr-ci.yml", "web/package.json", "web/package-lock.json",
    "web/scripts/run-browser-ci.mjs", "web/scripts/verify-p1-browser.mjs",
]


class StripAuthorizationRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        redirected = super().redirect_request(req, fp, code, msg, headers, newurl)
        if redirected is not None:
            redirected.remove_header("Authorization")
        return redirected


def fetch(path):
    opener = urllib.request.build_opener(StripAuthorizationRedirect())
    for attempt in range(3):
        request = urllib.request.Request(API + path, headers={
            "Authorization": "Bearer " + os.environ["GH_TOKEN"],
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "SecurityLearning-fixed-evidence-archive",
        })
        try:
            with opener.open(request, timeout=60) as response:
                return response.read()
        except (urllib.error.URLError, TimeoutError):
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def api(path):
    return json.loads(fetch(path))


def collection(path, key):
    result = []
    page = 1
    while True:
        data = api(path + ("&" if "?" in path else "?") + f"per_page=100&page={page}")
        result.extend(data[key])
        if len(data[key]) < 100:
            return result
        page += 1


def save_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def save_bytes(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return {"path": path.relative_to(OUT).as_posix(), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def main():
    assert os.environ["GITHUB_REPOSITORY"] == REPO, "unexpected repository"
    expected = json.loads(Path("ci-evidence/pr10-ci60-ci62-expected.json").read_text())
    assert expected["repository"] == REPO
    OUT.mkdir(exist_ok=True)
    save_json(OUT / "expected.json", expected)
    index = {
        "status": "INCOMPLETE", "repository": REPO,
        "archiveRunId": os.environ["GITHUB_RUN_ID"],
        "archiveRunAttempt": os.environ["GITHUB_RUN_ATTEMPT"],
        "archiveCommit": os.environ["GITHUB_SHA"], "runs": [],
        "scope": "Original ZIP bytes, source snapshots, run/job metadata and completed job logs. No reruns, merges or deployments.",
    }
    flashcard_contexts = []
    for fixed in expected["runs"]:
        run = api(f"/actions/runs/{fixed['id']}")
        assert run["head_sha"] == fixed["head"], "source run head changed"
        assert run["status"] == "completed" and run["conclusion"] == "success"
        target = OUT / f"ci-{fixed['number']}"
        save_json(target / "run.json", run)
        actual = collection(f"/actions/runs/{fixed['id']}/artifacts", "artifacts")
        key = lambda a: (a["id"], a["name"], a["digest"])
        assert sorted(map(key, actual)) == sorted(map(key, fixed["artifacts"])), "artifact inventory drift"
        save_json(target / "artifacts.json", actual)
        record = {"number": fixed["number"], "id": fixed["id"], "head": fixed["head"], "artifacts": [], "jobLogs": [], "sources": []}
        sources = {}
        for path in SOURCE_PATHS:
            source = api("/contents/" + path + "?ref=" + fixed["head"])
            assert source["encoding"] == "base64", "source bytes unavailable"
            content = base64.b64decode(source["content"])
            blob_sha = hashlib.sha1(f"blob {len(content)}\0".encode() + content).hexdigest()
            assert blob_sha == source["sha"], "source Git blob mismatch"
            saved = save_bytes(target / "sources" / path, content)
            sources[path] = saved["sha256"]
            record["sources"].append(saved)
        for artifact in actual:
            assert not artifact["expired"], "source artifact expired"
            content = fetch(f"/actions/artifacts/{artifact['id']}/zip")
            digest = "sha256:" + hashlib.sha256(content).hexdigest()
            assert digest == artifact["digest"], f"ZIP digest mismatch for artifact {artifact['id']}"
            with zipfile.ZipFile(io.BytesIO(content)) as archive:
                assert archive.testzip() is None, "ZIP CRC verification failed"
                if artifact["name"].startswith("flashcards-browser-"):
                    results = json.loads(archive.read("results.json"))
                    context = json.loads(archive.read("ci-context.json"))
                    outcomes = json.loads(archive.read("ci-outcomes.json"))
                    assert results["passed"] and len(results["checks"]) == 19
                    assert results["browserVersion"] == "156.0.8078.4"
                    assert results["requestedHead"] == fixed["head"]
                    assert results["checkedOutCommit"] == context["checkedOutCommit"]
                    assert outcomes["failureCause"] is None
                    for path in SOURCE_PATHS:
                        assert context["sourceSha256"][path] == sources[path], "flashcard source hash mismatch"
                    flashcard_contexts.append(context)
            saved = save_bytes(target / "artifacts" / f"{artifact['id']}.zip", content)
            record["artifacts"].append({**saved, "id": artifact["id"], "name": artifact["name"], "originalDigest": artifact["digest"], "verified": True})
            print(f"PASS CI {fixed['number']} artifact {artifact['id']} original ZIP SHA-256 and CRC", flush=True)
        jobs = collection(f"/actions/runs/{fixed['id']}/jobs?filter=latest", "jobs")
        save_json(target / "jobs.json", jobs)
        for job in jobs:
            assert job["status"] == "completed" and job["conclusion"] == "success"
            record["jobLogs"].append(save_bytes(target / "logs" / f"job-{job['id']}.log", fetch(f"/actions/jobs/{job['id']}/logs")))
        index["runs"].append(record)
        save_json(OUT / "INDEX.json", index)
    assert len(flashcard_contexts) == 2
    assert {c["mode"] for c in flashcard_contexts} == {"production", "development"}
    assert flashcard_contexts[0]["sourceSha256"] == flashcard_contexts[1]["sourceSha256"]
    assert flashcard_contexts[0]["checkedOutCommit"] == flashcard_contexts[1]["checkedOutCommit"]
    assert sum(len(r["artifacts"]) for r in index["runs"]) == 30
    index["status"] = "COMPLETE"
    index["originalZipCount"] = 30
    index["flashcardCheckpointResults"] = {"production": "19/19", "development": "19/19"}
    index["browserVersion"] = "156.0.8078.4"
    index["sourceHashesMatchAcrossModes"] = len(flashcard_contexts[0]["sourceSha256"])
    save_json(OUT / "INDEX.json", index)
    summary = "# PR #10 CI evidence archive\n\nVerified 30 original ZIPs from CI #60 (14) and CI #62 (16), source snapshots and completed job logs.\n\nCI #60 remains historical evidence without dedicated flashcard execution. CI #62 flashcards passed 19/19 per mode on Chromium 156.0.8078.4; source hashes match across both modes.\n\nINDEX.json records original IDs, digests and commits. SHA256SUMS covers the archived files. Original runs are unchanged. Archive retention is requested for 90 days; the uploaded artifact metadata provides the actual expiry.\n"
    (OUT / "README.md").write_text(summary, encoding="utf-8")
    files = sorted(p for p in OUT.rglob("*") if p.is_file() and p.name != "SHA256SUMS")
    (OUT / "SHA256SUMS").write_text("".join(hashlib.sha256(p.read_bytes()).hexdigest() + "  " + p.relative_to(OUT).as_posix() + "\n" for p in files), encoding="utf-8")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as output:
            output.write(summary)
    print("ARCHIVE_COMPLETE: 30/30 original ZIPs verified; flashcards 19/19 per mode; source hashes match", flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        OUT.mkdir(exist_ok=True)
        (OUT / "FAILURE.txt").write_text(type(error).__name__ + ": " + str(error) + "\n", encoding="utf-8")
        raise
