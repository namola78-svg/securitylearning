"""Run unchanged discovered tests in partitions, retaining completed test IDs."""
import argparse
import json
from pathlib import Path
import sys
import time
import unittest

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('root', type=Path)
parser.add_argument('index', type=int)
parser.add_argument('batches', type=int)
parser.add_argument('receipt', type=Path)
args = parser.parse_args()
root = args.root.resolve()
sys.path.insert(0, str(root / 'scripts'))
sys.path.insert(0, str(root / 'tests'))

def flatten(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from flatten(item)
        else:
            yield item

class RecordedResult(unittest.TextTestResult):
    def __init__(self, *pos, **kwargs):
        super().__init__(*pos, **kwargs)
        self.completed_ids = []

    def stopTest(self, test):
        self.completed_ids.append(test.id())
        super().stopTest(test)

tests = sorted(flatten(unittest.defaultTestLoader.discover(str(root / 'tests'))), key=lambda t: t.id())
assert 0 <= args.index < args.batches
selected = tests[args.index::args.batches]
ids = [t.id() for t in selected]
start = time.monotonic()
result = unittest.TextTestRunner(verbosity=2, resultclass=RecordedResult).run(unittest.TestSuite(selected))
complete = result.testsRun == len(ids) and result.completed_ids == ids
receipt = {'batch': args.index, 'batches': args.batches, 'discoveredTests': len(tests),
           'selectedTestIds': ids, 'completedTestIds': result.completed_ids,
           'testsRun': result.testsRun, 'skipped': len(result.skipped),
           'failures': len(result.failures), 'errors': len(result.errors),
           'unexpectedSuccesses': len(result.unexpectedSuccesses),
           'expectedFailures': len(result.expectedFailures),
           'failureDetails': [{'id': test.id(), 'traceback': detail} for test, detail in result.failures],
           'errorDetails': [{'id': test.id(), 'traceback': detail} for test, detail in result.errors],
           'seconds': round(time.monotonic() - start, 3),
           'status': 'PASS' if result.wasSuccessful() and complete and not result.skipped else 'FAIL'}
args.receipt.write_text(json.dumps(receipt, indent=2) + '\n')
raise SystemExit(0 if receipt['status'] == 'PASS' else 1)
