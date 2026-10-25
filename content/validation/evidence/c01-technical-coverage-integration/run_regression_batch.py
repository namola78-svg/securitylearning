"""Run a deterministic partition of the unchanged unittest suite."""
import argparse
import json
from pathlib import Path
import sys
import time
import unittest

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('root', type=Path)
p.add_argument('index', type=int)
p.add_argument('batches', type=int)
p.add_argument('receipt', type=Path)
a = p.parse_args()
root = a.root.resolve()
sys.path.insert(0, str(root / 'scripts'))
sys.path.insert(0, str(root / 'tests'))

def flatten(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from flatten(item)
        else:
            yield item

tests = sorted(flatten(unittest.defaultTestLoader.discover(str(root / 'tests'))), key=lambda t: t.id())
assert 0 <= a.index < a.batches
selected = tests[a.index::a.batches]
ids = [t.id() for t in selected]
start = time.monotonic()
result = unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(selected))
receipt = {'batch': a.index, 'batches': a.batches, 'discoveredTests': len(tests),
           'selectedTestIds': ids, 'testsRun': result.testsRun, 'skipped': len(result.skipped),
           'failures': len(result.failures), 'errors': len(result.errors),
           'unexpectedSuccesses': len(result.unexpectedSuccesses),
           'expectedFailures': len(result.expectedFailures),
           'seconds': round(time.monotonic() - start, 3),
           'status': 'PASS' if result.wasSuccessful() and result.testsRun == len(ids) and not result.skipped else 'FAIL'}
a.receipt.write_text(json.dumps(receipt, indent=2) + '\n')
raise SystemExit(0 if receipt['status'] == 'PASS' else 1)
