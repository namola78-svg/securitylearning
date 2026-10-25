"""Temporary deletion probes; keep index blob/counts consistent to isolate coverage."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile

root = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(root / 'scripts'))
from editorial_validation import validate_editorial

results = []
for case in ('card_removed', 'all_cards_removed', 'card_retagged', 'block_removed', 'question_removed', 'exercise_removed'):
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp)
        shutil.copytree(root / 'content', target / 'content')
        path = target / 'content/drafts/info-process-engineer/c12/module.json'
        module = json.loads(path.read_text())
        practice_path = path.parent / module['files']['practice']
        practice = json.loads(practice_path.read_text())
        if case == 'card_removed':
            module['assetReviewRecords'] = [a for a in module['assetReviewRecords'] if a['id'] != 'FC6']
        elif case == 'all_cards_removed':
            module['assetReviewRecords'] = [a for a in module['assetReviewRecords'] if not a['id'].startswith('FC')]
        elif case == 'card_retagged':
            next(a for a in module['assetReviewRecords'] if a['id'] == 'FC6')['id'] = 'SUPPLEMENT'
        elif case == 'block_removed':
            module['contentBlocks'] = [b for b in module['contentBlocks'] if b['id'] != 'B16']
            module['assetReviewRecords'] = [a for a in module['assetReviewRecords'] if a['id'] != 'B16']
        else:
            key = 'questions' if case == 'question_removed' else 'exercises'
            item = practice[key].pop()
            module['assetReviewRecords'] = [a for a in module['assetReviewRecords'] if a['id'] not in item['assetIds']]
            scoring = 'questionMaxPoints' if key == 'questions' else 'exerciseMaxPoints'
            practice['scoring'][scoring] -= item['rubric']['maxPoints']
            practice['scoring']['totalMaxPoints'] -= item['rubric']['maxPoints']
        path.write_text(json.dumps(module, ensure_ascii=False, indent=2) + '\n')
        practice_path.write_text(json.dumps(practice, ensure_ascii=False, indent=2) + '\n')
        ip = target / 'content/CANDIDATE_MODULE_INDEX.json'
        index = json.loads(ip.read_text())
        row = next(r for r in index['modules'] if r['candidateId'] == 'C12')
        for role, file in (('metadata', path), ('practice', practice_path)):
            raw = file.read_bytes()
            row['files'][role]['blobSha'] = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
        counts = {'cards': sum(a['id'].startswith('FC') for a in module['assetReviewRecords']),
                  'questions': len(practice['questions']), 'exercises': len(practice['exercises']),
                  'objectives': len(module['learningObjectives'])}
        for local, total in (('cards', 'repositoryCards'), ('questions', 'repositoryQuestions'),
                             ('exercises', 'repositoryExercises'), ('objectives', 'repositoryObjectives')):
            index['counts'][total] += counts[local] - row['repositoryCounts'][local]
        index['counts']['assetHoldRecords'] += len(module['assetReviewRecords']) - row['assetHoldRecords']
        row['repositoryCounts'] = counts
        row['assetHoldRecords'] = len(module['assetReviewRecords'])
        ip.write_text(json.dumps(index, ensure_ascii=False, indent=2) + '\n')
        result = validate_editorial(target)
        results.append({'case': case, 'status': result['status'], 'gates': result['gates']})
Path(sys.argv[2]).write_text(json.dumps(results, ensure_ascii=False, indent=2) + '\n')
print(json.dumps([{'case': r['case'], 'status': r['status'], 'errors': r['gates']['editorial'].get('errorCodes', [])} for r in results]))
