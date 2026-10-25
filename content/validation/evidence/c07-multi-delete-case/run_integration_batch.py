"""Capture a full regression partition's text only after its process exits."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('root')
p.add_argument('index', type=int)
p.add_argument('prefix')
a = p.parse_args()
receipt = Path(a.prefix + '.json').resolve()
command = [sys.executable, str(Path('run_definition_regressions.py').resolve()),
           str(Path(a.root).resolve()), str(a.index), '4', str(receipt)]
result = subprocess.run(command, capture_output=True, text=True)
Path(a.prefix + '.log').write_text(result.stdout + result.stderr)
if receipt.exists():
    data = json.loads(receipt.read_text())
    data['processExitCode'] = result.returncode
    data['logSavedAfterProcessExit'] = True
    receipt.write_text(json.dumps(data, indent=2) + '\n')
print(json.dumps({'batch': a.index, 'exitCode': result.returncode,
                  'receiptExists': receipt.exists(), 'textBytes': len(result.stdout + result.stderr)}))
raise SystemExit(result.returncode)
