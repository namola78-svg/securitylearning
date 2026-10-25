"""Isolate fence structure failures using temporary editorial copies."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile

root = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(root / 'scripts'))
from editorial_validation import validate_editorial

cases = ('unclosed_backticks', 'unclosed_tildes', 'indented_backticks', 'indented_tildes',
         'mismatched_closer', 'text_after_closer', 'literal_boundary_in_answer',
         'literal_duplicate_anchor', 'literal_missing_link')
results = []
for case in cases:
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp)
        shutil.copytree(root / 'content', target / 'content')
        base = target / 'content/drafts/info-process-engineer/c12'
        path = base / 'answers.ko.md'
        text = path.read_text()
        practice = json.loads((base / 'practice.ko.json').read_text())
        q1 = practice['questions'][0]
        first, second = text.index('<a id="q1">'), text.index('<a id="q2">')
        fake = '<a id="q1"></a>\n' + q1['modelAnswer'] + '\n' + q1['rationale'] + '\n'
        if case.startswith(('unclosed_', 'indented_')) or case in ('mismatched_closer', 'text_after_closer'):
            text = text[:first] + '## Removed answer section\n\nThis answer is missing.\n\n' + text[second:]
            wrappers = {
                'unclosed_backticks': ('```html\n', ''),
                'unclosed_tildes': ('~~~html\n', ''),
                'indented_backticks': ('  ```html\n', '  ```\n'),
                'indented_tildes': ('   ~~~html\n', '   ~~~\n'),
                'mismatched_closer': ('```html\n~~~\n', ''),
                'text_after_closer': ('```html\n```not-a-closing-fence\n', ''),
            }
            prefix, suffix = wrappers[case]
            text += '\n' + prefix + fake + suffix
        elif case == 'literal_boundary_in_answer':
            text = text[:first] + text[first:].replace('<a id="q1"></a>',
                '<a id="q1"></a>\n\n```html\n<a id="example-only"></a>\n```\n', 1)
        elif case == 'literal_duplicate_anchor':
            text += '\n```html\n<a id="q1"></a>\n```\n'
        else:
            text += '\n  ```markdown\n[example](nonexistent-example-file.md)\n  ```\n'
        path.write_text(text)
        ip = target / 'content/CANDIDATE_MODULE_INDEX.json'
        index = json.loads(ip.read_text())
        row = next(r for r in index['modules'] if r['candidateId'] == 'C12')
        raw = path.read_bytes()
        row['files']['answers']['blobSha'] = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
        ip.write_text(json.dumps(index, ensure_ascii=False, indent=2) + '\n')
        result = validate_editorial(target)
        results.append({'case': case, 'expected': 'PASS' if case.startswith('literal_') else 'FAIL',
                        'status': result['status'], 'gates': result['gates']})
Path(sys.argv[2]).write_text(json.dumps(results, ensure_ascii=False, indent=2) + '\n')
print(json.dumps([{'case': r['case'], 'status': r['status'], 'expected': r['expected'],
                   'codes': r['gates']['editorial'].get('errorCodes', [])} for r in results]))
