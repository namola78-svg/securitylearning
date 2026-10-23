#!/usr/bin/env bash
set -euo pipefail
# CI #96 stalled fetching fonts over this runner's HTTP Azure Ubuntu mirror.
# Use the signed Ubuntu archive directly; the Azure HTTPS mirror also stalled
# in the diagnostic run. Preserve suites, components and package selection.
sudo python3 - <<'PY'
from pathlib import Path
paths = [Path('/etc/apt/apt-mirrors.txt'), Path('/etc/apt/sources.list')]
paths += list(Path('/etc/apt/sources.list.d').glob('*.sources'))
paths += list(Path('/etc/apt/sources.list.d').glob('*.list'))
for path in paths:
    if path.is_file():
        before = path.read_text()
        after = before.replace('http://azure.archive.ubuntu.com/ubuntu', 'https://archive.ubuntu.com/ubuntu').replace('https://azure.archive.ubuntu.com/ubuntu', 'https://archive.ubuntu.com/ubuntu')
        if after != before:
            path.write_text(after)
            print('Use the official HTTPS Ubuntu archive:', path)
Path('/etc/apt/apt.conf.d/99-securitylearning-ci').write_text(
    'Acquire::Retries "2";\nAcquire::http::Timeout "30";\nAcquire::https::Timeout "30";\n')
PY
npx --no-install playwright install-deps chromium
