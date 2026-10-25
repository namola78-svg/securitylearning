"""Compare asset target corruption against a fixed local validator checkout."""
import argparse
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('root', type=Path)
parser.add_argument('output', type=Path)
args = parser.parse_args()
sys.path.insert(0, str(args.root / 'scripts'))
from editorial_validation import validate_editorial

cases = [('lesson_file', 'LESSON', 'answers.ko.md', None),
         ('question_file', 'Q1', 'answers.ko.md', 'q1'),
         ('exercise_file', 'EX1', 'answers.ko.md', 'ex1'),
         ('block_file', 'B1', 'answers.ko.md', 'q1'),
         ('card_file', 'FC1', 'answers.ko.md', 'q1'),
         ('block_anchor', 'B1', 'lesson.ko.md', 'block-2')]
results = []
for name, asset_id, target, fragment in cases:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        shutil.copytree(args.root / 'content', root / 'content')
        path = root / 'content/drafts/info-process-engineer/c12/module.json'
        data = json.loads(path.read_text())
        asset = next(a for a in data['assetReviewRecords'] if a['id'] == asset_id)
        asset['file'] = target
        asset.pop('jsonPointer', None)
        asset['fragment'] = fragment
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n')
        index_path = root / 'content/CANDIDATE_MODULE_INDEX.json'
        index = json.loads(index_path.read_text())
        row = next(r for r in index['modules'] if r['candidateId'] == 'C12')
        raw = path.read_bytes()
        row['files']['metadata']['blobSha'] = hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
        index_path.write_text(json.dumps(index, ensure_ascii=False, indent=2)+'\n')
        result = validate_editorial(root)
        results.append({'case': name, 'status': result['status'], 'gates': result['gates']})
args.output.write_text(json.dumps({'cases': results}, ensure_ascii=False, indent=2)+'\n')
print([(r['case'],r['status']) for r in results])
