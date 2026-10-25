"""Capture each selected unittest's completion without treating skips as PASS."""
import argparse
from datetime import datetime
from zoneinfo import ZoneInfo
import hashlib
import json
from pathlib import Path
import platform
import sys
import unittest

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--root', type=Path, required=True)
p.add_argument('--output', type=Path, required=True)
p.add_argument('--batch', type=int, required=True)
p.add_argument('--batches', type=int, default=4)
a = p.parse_args()
root = a.root.resolve()
sys.path.insert(0, str(root / 'tests'))
sys.path.insert(0, str(root / 'scripts'))

def flatten(suite):
    for value in suite:
        if isinstance(value, unittest.TestSuite):
            yield from flatten(value)
        else:
            yield value

all_tests = list(flatten(unittest.defaultTestLoader.discover(str(root / 'tests'), 'test_*.py')))
selected = all_tests[a.batch::a.batches]

class Result(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.completed = []
        self.passed = []
    def stopTest(self, test):
        self.completed.append(test.id())
        super().stopTest(test)
    def addSuccess(self, test):
        self.passed.append(test.id())
        super().addSuccess(test)

started = datetime.now(ZoneInfo('Asia/Seoul')).isoformat()
r = unittest.TextTestRunner(verbosity=2, resultclass=Result).run(unittest.TestSuite(selected))
result = dict(format='securitylearning.c04-integration-regression-batch', formatRevision=1,
              sourceHead='c99cdbf254fb2ee14e3624a376d77ba90338369f',
              startedAt=started, completedAt=datetime.now(ZoneInfo('Asia/Seoul')).isoformat(),
              pythonVersion=platform.python_version(), batch=a.batch, batches=a.batches,
              discoveredCount=len(all_tests), selectedIds=[t.id() for t in selected],
              completedIds=r.completed, passedIds=r.passed,
              skipped=[dict(id=t.id(), reason=reason) for t, reason in r.skipped],
              failures=[dict(id=t.id(), traceback=trace) for t, trace in r.failures],
              errors=[dict(id=t.id(), traceback=trace) for t, trace in r.errors],
              testsRun=r.testsRun, unittestWasSuccessful=r.wasSuccessful(),
              status='FAIL' if not r.wasSuccessful() else ('PARTIAL' if r.skipped else 'PASS'),
              expertReview='HOLD', rightsStatus='UNKNOWN', publicationDecision='HOLD', publishable=False)
a.output.parent.mkdir(parents=True, exist_ok=True)
a.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
raise SystemExit(0 if r.wasSuccessful() else 1)
