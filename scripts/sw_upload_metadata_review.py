"""TD07 editorial reuse QA and synthetic replay. Never promotes approval or writes data."""
from __future__ import annotations
import collections
import copy
from importlib.metadata import version
import json
from pathlib import Path
import re
import subprocess
import sys
from sw_object_authorization_review import load, local, local_schema, pointer, require, sha, value_sha

PACKAGE = Path('content/drafts/sw-weakness/upload-metadata')
SCHEMA = PACKAGE / 'package.schema.json'
V6 = Path('content/bridges/handbook-v47/package-extension-v6.json')
V7 = Path('content/bridges/handbook-v47/package-extension-v7.json')
BASE = '2006a63a2619ac45f83af6939f87a984d869c620'


def source_values(root):
    records = load(root / 'content/bridges/handbook-v47/source-values.json')['records']
    recs = {r['pointer']: r for r in records}
    td = recs['/sevenTrackDomainContent']['value']['lessons'][6]
    return recs, td


def schema_validate(root, data, kind):
    from jsonschema import Draft202012Validator
    from referencing import Registry
    require(sha(root / SCHEMA) == PACKAGE_SCHEMA_SHA256, 'PACKAGE_SCHEMA_CHANGED')
    schema = load(root / SCHEMA)
    local_schema(schema)
    Draft202012Validator.check_schema(schema)

    def deny(uri):
        raise ValueError('EXTERNAL_SCHEMA_RETRIEVAL:' + str(uri))

    validator = Draft202012Validator({**schema, '$ref': '#/$defs/' + kind}, registry=Registry(retrieve=deny))
    errors = list(validator.iter_errors(data))
    require(not errors, 'SCHEMA_INVALID:' + kind + ':' + ';'.join(e.message for e in errors))


def objective_paths(p):
    paths = []
    for objective in p['objectives']:
        row = {'programmeId': p['programme']['id'], 'packageId': p['packageId'],
               'objectiveId': objective['id'], 'objectiveCode': objective['code']}
        for kind in ['block', 'question', 'flashcard', 'practice']:
            row[kind] = [e['id'] for e in p['entities'] if e['kind'] == kind and any(
                r['source'] == e['id'] and r['predicate'] == 'targetsObjective' and
                r['target'] == objective['id'] for r in p['relations'])]
            require(bool(row[kind]), 'OBJECTIVE_PATH_MISSING:' + objective['code'] + ':' + kind)
        row['explanationViaQuestion'] = [r['target'] for r in p['relations']
                                        if r['predicate'] == 'hasExplanation' and r['source'] in row['question']]
        require(bool(row['explanationViaQuestion']), 'EXPLANATION_PATH_MISSING')
        paths.append(row)
    return paths


def validate_package(root, p=None):
    root = Path(root).resolve()
    folder = root / PACKAGE
    p = load(folder / 'learning-package.json') if p is None else p
    practice, cards = load(folder / 'practice.ko.json'), load(folder / 'flashcards.ko.json')
    for data, kind in [(p, 'package'), (practice, 'practice'), (cards, 'flashcards')]:
        schema_validate(root, data, kind)
    _, td = source_values(root)
    require(p['titleKo'] == td['title'], 'SOURCE_TITLE_CHANGED')
    require(p['objectives'] == [{k: o[k] for k in ['id', 'code', 'text']} for o in td['learningObjectives']], 'OBJECTIVE_REUSE_CHANGED')
    require(p['entities'][0]['id'] == td['id'], 'LESSON_ID_CHANGED')
    for original, question in zip(td['questions'], practice['questions'], strict=True):
        for old, new in [('id', 'id'), ('code', 'code'), ('prompt', 'prompt'), ('answer', 'modelAnswer'),
                         ('explanation', 'explanation'), ('answerCriteria', 'answerCriteria'),
                         ('objectiveIds', 'objectiveIds'), ('conceptIds', 'conceptIds')]:
            require(original[old] == question[new], 'QUESTION_REUSE_CHANGED:' + old)
    recs, _ = source_values(root)
    for concept in p['concepts']:
        src = next(r['value'] for r in recs.values() if r['value'].get('id') == concept['id'])
        require(concept == {'id': src['id'], 'code': src['code'], 'titleKo': src['prefLabel']['value'],
                            'definitionKo': src['definition']}, 'CONCEPT_REUSE_CHANGED')
    require([c['id'] for c in p['concepts']] == td['conceptIds'], 'CONCEPT_ID_CHANGED')
    lesson = (folder / 'lesson.ko.md').read_text()
    for section in td['sections']:
        require(section['title'] in lesson and all(s in lesson for s in section['paragraphs']), 'SOURCE_SECTION_CHANGED')
    ids = [e['id'] for e in p['entities']]
    require(len(set(ids)) == len(ids), 'DUPLICATE_ENTITY_ID')
    by_id = {e['id']: e for e in p['entities']}
    rights = [r['entityId'] for r in p['assetReviewRecords']]
    require(len(rights) == len(set(rights)) and set(rights) == set(ids), 'RIGHTS_COVERAGE')
    counts = collections.Counter(e['kind'] for e in p['entities'])
    actual = {'entities': len(ids), 'relations': len(p['relations'])}
    actual.update({key: counts[kind] for key, kind in [('objectives', 'objective'), ('blocks', 'block'),
        ('scenarioEvidence', 'scenario-evidence'), ('questions', 'question'), ('explanations', 'explanation'),
        ('cards', 'flashcard'), ('exercises', 'practice'), ('concepts', 'concept'), ('references', 'reference')]})
    require(p['counts'] == actual, 'COUNTS_MISMATCH')
    for entity in p['entities']:
        loc = entity['locator']
        file = local(folder, loc['file'])
        if 'jsonPointer' in loc:
            value = pointer(p if loc['file'] == 'learning-package.json' else load(file), loc['jsonPointer'])
            require(value.get('id') == entity['id'] if isinstance(value, dict) else value == entity['labelKo'], 'LOCATOR_VALUE_MISMATCH')
        else:
            require('id="' + loc['fragment'] + '"' in file.read_text(), 'FRAGMENT_MISSING')
    triples = [(r['source'], r['predicate'], r['target']) for r in p['relations']]
    require(len(triples) == len(set(triples)), 'DUPLICATE_RELATION')
    for source, predicate, target in triples:
        require(source in by_id and target in by_id, 'DANGLING_RELATION')
        target_kind = {'targetsObjective': 'objective', 'usesConcept': 'concept', 'usesEvidence': 'scenario-evidence',
                       'hasExplanation': 'explanation', 'citesPrimarySource': 'reference'}.get(predicate)
        require(target_kind is None or by_id[target]['kind'] == target_kind, 'WRONG_RELATION_TARGET_KIND')
    for item in practice['questions'] + cards['cards'] + [practice['exercise']]:
        for key, pred in [('objectiveIds', 'targetsObjective'), ('conceptIds', 'usesConcept'), ('scenarioEvidenceIds', 'usesEvidence')]:
            require(set(item.get(key, [])) == {r['target'] for r in p['relations'] if r['source'] == item['id'] and r['predicate'] == pred}, 'CONTENT_GRAPH_MISMATCH')
    for question in practice['questions']:
        explanations = [t for s, pred, t in triples if s == question['id'] and pred == 'hasExplanation']
        require(len(explanations) == 1, 'QUESTION_EXPLANATION_MISSING')
        require(by_id[explanations[0]]['labelKo'] == question['explanation'], 'EXPLANATION_TEXT_CHANGED')
    paths = objective_paths(p)
    return {'counts': actual, 'objectivePaths': paths, 'ids': ids}


def review(root):
    root = Path(root).resolve()
    folder = root / PACKAGE
    scope = load(folder / 'source-scope.json')
    require(sha(folder / 'source-scope.json') == SOURCE_SCOPE_SHA256, 'SOURCE_SCOPE_CHANGED')
    require(scope['baseHead'] == BASE, 'BASE_DRIFT')
    observed = {}
    for pin in scope['sourceFilePins']:
        file = local(root, pin['path'])
        require(sha(file) == pin['sha256'], 'SOURCE_CHANGED:' + pin['path'])
        import hashlib
        data = file.read_bytes()
        require(hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest() == pin['blobSha'], 'SOURCE_BLOB_CHANGED')
        observed[pin['path']] = pin['sha256']
    dependencies = {}
    for line in (root / 'content/validation/schema-engine-linux-cp312.lock').read_text().splitlines():
        if not line or line.startswith('#'):
            continue
        match = re.fullmatch(r'([\w-]+)==([^ ]+) --hash=sha256:([0-9a-f]{64})', line)
        require(match is not None, 'DEPENDENCY_LOCK_SYNTAX')
        name, expected, _ = match.groups()
        require(version(name) == expected, 'DEPENDENCY_VERSION:' + name)
        dependencies[name] = expected
    require(len(dependencies) == 6, 'DEPENDENCY_COUNT')
    recs, td = source_values(root)
    for pin in scope['selectedValuePins']:
        prefix = max((s for s in recs if pin['pointer'] == s or pin['pointer'].startswith(s + '/')), key=len)
        src = pointer(recs[prefix]['value'], pin['pointer'][len(prefix):])
        require(value_sha(src) == pin['valueSha256'] and src['id'] == pin['id'], 'SELECTED_SOURCE_CHANGED')
        require(src['reviewState'] == pin['sourceReviewState'] == 'NOT_REVIEWED', 'SOURCE_APPROVAL_ESCALATED')
    require(scope['sourceCaseTable'] == td['caseTable'] and scope['sourceWorksheet'] == td['worksheet'] and
            scope['sourcePinsPreserved'] == td['sourcePins'], 'ORIGINAL_STATE_CHANGED')
    p = load(folder / 'learning-package.json')
    for pin in p['files']:
        require(sha(local(folder, pin['path'])) == pin['sha256'], 'PACKAGE_FILE_CHANGED:' + pin['path'])
    require({x['path'] for x in p['files']} == {f.name for f in folder.iterdir() if f.is_file() and f.name != 'learning-package.json'}, 'PACKAGE_FILE_COVERAGE')
    result = validate_package(root, p)
    reused = [td['id']] + td['objectiveIds'] + [q['id'] for q in td['questions']] + td['conceptIds']
    require(scope['reusedEditorialIds'] == reused and len(reused) == 8, 'REUSE_ID_SET')
    require(set(scope['newEditorialIds']) == set(result['ids']) - set(reused) and len(scope['newEditorialIds']) == 16, 'NEW_ID_SET')
    old, new = load(root / V6), load(root / V7)
    require(new['baseHead'] == BASE and new['basePr'] == 123 and new['formatRevision'] == 7, 'INDEX_BASE_DRIFT')
    require(len(new['programmes']) == 7, 'PROGRAMME_COUNT')
    require(new['objectivePaths'] == old['objectivePaths'] + result['objectivePaths'], 'INDEX_OBJECTIVE_PATHS_CHANGED')
    all_ids, packages, relations, concepts = [], 0, 0, 0
    for before, after in zip(old['programmes'], new['programmes'], strict=True):
        expected = copy.deepcopy(before)
        if after['programmeId'] == p['programme']['id']:
            data = (folder / 'learning-package.json').read_bytes()
            expected['repositoryPackages'].append({'path': str(PACKAGE / 'learning-package.json'), 'packageId': p['packageId'],
                'gitBlobSha': hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()})
        require(after == expected, 'PRESERVED_INDEX_ROW_CHANGED')
        for item in after['repositoryPackages']:
            package = load(local(root, item['path']))
            all_ids.extend(e['id'] for e in package['entities'])
            packages += 1
            relations += len(package['relations'])
            concepts += len(package['concepts'])
    require(len(set(all_ids)) == len(all_ids) == 250, 'CROSS_PACKAGE_ID_COLLISION')
    for key, actual in [('independentPackages', packages), ('packageEntities', len(all_ids)),
                        ('packageInternalRelations', relations), ('packageConceptEntries', concepts), ('packageObjectivePaths', len(new['objectivePaths']))]:
        require(new['counts'][key] == actual, 'INDEX_COUNTS_CHANGED:' + key)
    require(new['counts']['reusedHandbookReadings'] == 14 and new['counts']['completedProgrammes'] == 0 and
            new['counts']['legacyCandidateModules'] == 17 and new['officialMappings'] == [] and
            new['expertApproval'] == new['rightsApproval'] == new['publicationDecision'] == 'HOLD' and
            new['rightsStatus'] == 'UNKNOWN' and new['publishable'] is False, 'INDEX_APPROVAL_OR_SCOPE_CHANGED')
    require(new['manuscriptAccounting'] == {'newStandaloneLessons': 0, 'reusedStandaloneLessons': 1,
        'newSupplementarySections': 1, 'reusedSections': 3, 'newQuestions': 0, 'reusedQuestionAnswerExplanationPairs': 2,
        'newFlashcards': 3, 'adaptedExercises': 1, 'uniqueHandbookReadingTotal': 14, 'doNotAddReadingAndPackageCounts': True}, 'ACCOUNTING_CHANGED')
    replay = subprocess.run([sys.executable, str(folder / 'verify_lab.py')], capture_output=True, text=True, timeout=20)
    require(replay.returncode == 0, 'SYNTHETIC_REPLAY_FAILED:' + replay.stdout + replay.stderr)
    actual = json.loads(replay.stdout)
    saved = load(folder / 'execution.receipt.json')
    saved['python'] = actual['python']
    require(actual == saved and actual['status'] == 'PASS', 'RECEIPT_MISMATCH')
    require(actual['originalCaseExecutionState'] == 'AUTHOR_EXPECTATION_NOT_EXECUTED' and
            actual['actualFileContentSafety'] == actual['actualUploadAuthorization'] == actual['actualUpload'] == 'NOT_RUN', 'EXECUTION_SCOPE_CHANGED')
    links = 0
    for file in list(folder.glob('*.md')) + [root / 'content/bridges/handbook-v47/PACKAGES_V7.ko.md']:
        for target in re.findall(r'(?<!!)\[[^\]]+\]\(([^)]+)\)', file.read_text()):
            if target.startswith(('https:', 'http:', '#')):
                continue
            local(root, file.parent.relative_to(root) / target.split('#')[0])
            links += 1
    for path, digest in observed.items():
        require(sha(local(root, path)) == digest, 'SOURCE_CHANGED_DURING_READ')
    return {'status': 'PASS', 'scope': 'TD07_EDITORIAL_REUSE_AND_SYNTHETIC_METADATA_ONLY', 'baseHead': BASE,
        'dependencies': dependencies, 'newSchemaDocuments': 3, 'sourceFilePins': len(observed),
        'packageCounts': result['counts'], 'reusedEditorialIds': 8, 'newEditorialIds': 16,
        'sevenPackageUniqueEntityIds': len(set(all_ids)), 'sevenPackageInternalRelations': relations,
        'objectivePaths': result['objectivePaths'], 'localLinksChecked': links,
        'originalCaseExecutionState': 'AUTHOR_EXPECTATION_NOT_EXECUTED',
        'newSyntheticCases': len(actual['observations']), 'negativeControlsDetected': len(actual['negativeControls']),
        'actualFileContentSafety': 'NOT_RUN', 'actualUploadAuthorization': 'NOT_RUN', 'actualUpload': 'NOT_RUN',
        'learnerState': 'NOT_OBSERVED', 'canonicalWrites': 0, 'learnerEvidenceWrites': 0,
        'officialMappingApproval': 'HOLD', 'canonicalApproval': 'HOLD', 'expertApproval': 'HOLD',
        'rightsStatus': 'UNKNOWN', 'rightsApproval': 'HOLD', 'publicationDecision': 'HOLD', 'publishable': False}


PACKAGE_SCHEMA_SHA256 = 'a78e8541a0068cf1ec155f8495a98d63fac3081876bbd90dce0684a369955bc0'
SOURCE_SCOPE_SHA256 = '8e52f126d06664a10449b574f9026a77dac302c0c52fae8d9b08d553ab0fc8fc'

if __name__ == '__main__':
    try:
        print(json.dumps(review(Path(__file__).resolve().parents[1]), ensure_ascii=False, indent=2))
    except Exception as error:
        print(json.dumps({'status': 'FAIL', 'error': str(error), 'publishable': False}, ensure_ascii=False))
        raise SystemExit(1)
