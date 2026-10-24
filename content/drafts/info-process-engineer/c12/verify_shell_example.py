"""Reproduce only the adjacent, original shell exercise in a temporary folder.

No eval, shell=True, external network, startup file inheritance, app imports or
changes to the repository script's executable bit. Print one current receipt.
"""
from pathlib import Path
from datetime import datetime, timezone
import errno
import hashlib
import json
import os
import platform
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
CHILD_ENV = {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8"}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run():
    cases = json.loads((ROOT / "shell-cases.json").read_text(encoding="utf-8"))["cases"]
    if len(cases) != 7 or os.name != "posix":
        raise RuntimeError("This exercise requires the seven source cases and a POSIX host; it is not a POSIX certification.")
    syntax = []
    observations = []
    direct = []

    def invoke(args, cwd):
        result = subprocess.run(args, cwd=cwd, env=CHILD_ENV, stdin=subprocess.DEVNULL,
                                capture_output=True, text=True, encoding="utf-8", timeout=5, shell=False)
        return {"exit": result.returncode, "stdout": result.stdout, "stderr": result.stderr}

    def matched(observed, case):
        return observed == {"exit": case["expectedExit"], "stdout": case["expectedStdout"], "stderr": case["expectedStderr"]}

    with tempfile.TemporaryDirectory(prefix="sl-c12-example-") as name:
        directory = Path(name)
        script = directory / "lesson.sh"
        script.write_bytes((ROOT / "lesson.sh").read_bytes())
        script.chmod(0o600)
        for shell in ("/bin/sh", "/bin/bash"):
            parsed = invoke([shell, "-n", str(script)], directory)
            if parsed != {"exit": 0, "stdout": "", "stderr": ""}:
                raise RuntimeError("Syntax check failed: " + shell)
            syntax.append({"invoked": shell, "resolved": os.path.realpath(shell), **parsed, "passed": True})
            for case in cases:
                observed = invoke([shell, str(script), *case["args"]], directory)
                if not matched(observed, case):
                    raise RuntimeError("Unexpected output: " + shell + " " + case["caseId"])
                observations.append({"invoked": shell, "resolved": os.path.realpath(shell), "caseId": case["caseId"],
                                     "fileMode": "0600", **observed, "expectedMatched": True})
        try:
            invoke([str(script), "온톨로지"], directory)
        except PermissionError as error:
            if error.errno != errno.EACCES:
                raise
            direct.append({"fileMode": "0600", "invocation": "DIRECT", "observed": "PermissionError",
                           "errno": error.errno, "expectedMatched": True})
        else:
            raise RuntimeError("Direct invocation of the non-executable temporary file unexpectedly succeeded")
        script.chmod(0o700)
        observed = invoke([str(script), "온톨로지"], directory)
        case = next(case for case in cases if case["caseId"] == "S02")
        if not matched(observed, case):
            raise RuntimeError("Unexpected direct shebang result")
        direct.append({"fileMode": "0700", "invocation": "DIRECT_VIA_SHEBANG", "shebang": "#!/bin/sh",
                       "resolvedInterpreter": os.path.realpath("/bin/sh"), **observed, "expectedMatched": True})
    bash_version = invoke(["/bin/bash", "--version"], ROOT)["stdout"].splitlines()[0]
    package = invoke(["/usr/bin/dpkg-query", "-W", "-f=${Version}", "dash"], ROOT)
    if package["exit"] != 0:
        raise RuntimeError("Cannot record dash distribution package version")
    return {
        "format": "securitylearning.editorial-example-execution-receipt",
        "formatRevision": 1,
        "status": "PASSED",
        "executedAt": datetime.now(timezone.utc).isoformat(),
        "pythonVersion": platform.python_version(),
        "hostSystem": platform.system(),
        "scope": "C12_LOCAL_SHELL_EXERCISE_ONLY",
        "childEnvironment": CHILD_ENV,
        "environmentPolicy": "EXPLICIT_MINIMAL_NO_INHERITED_STARTUP_VARIABLES",
        "bashVersion": bash_version,
        "dashPackageVersion": package["stdout"],
        "inputFilesSha256": {filename: sha(ROOT / filename) for filename in ("lesson.sh", "shell-cases.json", "verify_shell_example.py")},
        "syntaxChecks": syntax,
        "cases": observations,
        "directInvocationChecks": direct,
        "caseRunCount": len(observations),
        "syntaxCheckCount": len(syntax),
        "directInvocationCheckCount": len(direct),
        "checkCount": len(syntax) + len(observations) + len(direct),
        "temporaryCopyRemoved": True,
        "repositoryScriptModeChanged": False,
        "currentExecutionDistinctFromInheritedRecord": True,
        "posixCertification": False,
        "networkExecution": "NOT_RUN",
        "productTests": "NOT_RUN",
        "limits": ["Only these two local interpreters, seven original argument cases and two invocation modes", "Not all POSIX, Bash extensions, operating systems or exam scope", "No ontology, mapping, expert, rights or publication approval"],
        "publicationDecision": "HOLD",
        "publishable": False,
    }


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=2))
