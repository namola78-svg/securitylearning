"""Validate reused handbook content and editorial programme links without granting approval."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = 'content/bridges/handbook-v47'
PROGRAMMES = {
    'cred:isms_p_auditor': 'credential', 'cred:cppg': 'credential',
    'cred:info_sec_engineer': 'credential', 'cred:info_sec_industrial_engineer': 'credential',
    'prog:sw_weakness_diagnostician': 'program', 'cred:info_process_engineer': 'credential',
    'cred:info_process_industrial_engineer': 'credential',
}
LAYERS = ('sevenTrackAccessContent', 'sevenTrackDomainContent')


def sha256(raw):
    return hashlib.sha256(raw).hexdigest()


def value_sha(value):
    return sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                            separators=(',', ':'), allow_nan=False).encode())


def git_sha(raw):
    return hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def read_json(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError('DUPLICATE_JSON_KEY')
            result[key] = value
        return result
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique)


def safe_path(root, relative):
    if not isinstance(relative, str) or '\\' in relative:
        raise ValueError('UNSAFE_PATH')
    p = PurePosixPath(relative)
    if p.is_absolute() or '..' in p.parts or not p.parts:
        raise ValueError('UNSAFE_PATH')
    resolved = (root / relative).resolve()
    if not resolved.is_relative_to(root.resolve()):
        raise ValueError('UNSAFE_PATH')
    return resolved


def selected_value(snapshot, pointer):
    records = {r['pointer']: r['value'] for r in snapshot['records']}
    if pointer in records:
        return records[pointer]
    for base in sorted(records, key=len, reverse=True):
        if pointer.startswith(base + '/'):
            value = records[base]
            for key in pointer[len(base) + 1:].split('/'):
                key = key.replace('~1', '/').replace('~0', '~')
                value = value[int(key)] if isinstance(value, list) else value[key]
            return value
    raise ValueError('SOURCE_POINTER_MISSING')


def walk(value):
    if isinstance(value, dict):
        yield value
        for item in value.values():
            yield from walk(item)
    elif isinstance(value, list):
        for item in value:
            yield from walk(item)


def reconciliation(root, manifest, snapshot):
    source_questions = {r['value']['id']: r['value'] for r in snapshot['records']
                        if r['pointer'].startswith('/entities/') and r['value'].get('kind') == 'Question'}
    entries, variants = [], []
    normal = lambda text: ' '.join(text.split())
    for pin in manifest['practiceFiles']:
        path = safe_path(root, pin['path'])
        if git_sha(path.read_bytes()) != pin['blobSha']:
            raise ValueError('PRACTICE_INPUT_CHANGED')
        practice = read_json(path)
        for i, question in enumerate(practice['questions']):
            original = source_questions[question['sourceEntityId']]
            github = {k: question[v] for k, v in [('prompt', 'prompt'), ('answer', 'modelAnswer'), ('explanation', 'rationale')]}
            handbook = {k: original[k] for k in github}
            matches = {k: normal(github[k]) == normal(handbook[k]) for k in github}
            entry = {'path': pin['path'], 'pointer': '/questions/' + str(i), 'repositoryQuestionId': question['id'],
                     'sourceEntityId': original['id'], 'matches': matches,
                     'repositoryTextSha256': value_sha(github), 'handbookTextSha256': value_sha(handbook),
                     'resolution': 'TEXT_MATCH_NOT_APPROVAL' if all(matches.values()) else 'REVIEW_REQUIRED',
                     'reviewer': None, 'decision': None}
            entries.append(entry)
            if not all(matches.values()):
                variants.append({**entry, 'github': github, 'handbook': handbook})
    if len(entries) != 166 or len({e['sourceEntityId'] for e in entries}) != 166:
        raise ValueError('QUESTION_ID_LINEAGE_INVALID')
    return {'format': 'securitylearning.handbook-question-reconciliation', 'formatRevision': 1,
            'baseCommit': manifest['base']['sha'], 'handbookVersion': 47,
            'comparison': 'Whitespace-normalized prompt/answer/explanation only; no semantic equivalence or adjudication.',
            'counts': {'questions': len(entries), 'allFieldsMatch': len(entries) - len(variants), 'variants': len(variants),
                       **{k + 'Matches': sum(e['matches'][k] for e in entries) for k in ('prompt', 'answer', 'explanation')}},
            'entries': entries, 'variants': variants, 'canonicalWrites': 0, 'humanDecisions': 0,
            'publicationDecision': 'HOLD', 'publishable': False}


def course_markdown(programme, manifest, snapshot):
    name = programme['nameKo']
    lines = ['# ' + name + ' — 기존 교재 연결 원고', '',
             '기존 교재 v47에서 재사용한 초안이다. 신규 집필·공식 출제범위 충족·과정 전체 완성을 뜻하지 않는다.', '',
             '- 과정 ID: `' + programme['programmeId'] + '`', '- 내부 유형: `' + programme['type'] + '`',
             '- 연결: EDITORIAL_AUDIENCE_ONLY / PROPOSED', '- 전문가 미검토 · 권리 UNKNOWN · 공개 HOLD',
             '- 원본 검토 상태 NOT_REVIEWED와 원본 ID를 보존한다. 학습자 수행·점수는 관찰하지 않았다.', '',
             '[연결 데이터](../bridge.json) · [원본 값과 출처](../source-values.json) · [문항 차이 대장](../question-reconciliation.json)', '']
    for binding in manifest['readingBindings']:
        if binding['programmeId'] != programme['programmeId']:
            continue
        lesson = selected_value(snapshot, binding['readingPointer'])
        lines += ['## ' + lesson['code'] + ' — ' + lesson['title'], '',
                  '원고 ID: `' + lesson['id'] + '`', '', '관점: ' + lesson['perspective'], '', '### 학습목표', '']
        for objective in lesson['learningObjectives']:
            lines += ['- ' + objective['code'] + ': ' + objective['text']]
        lines += ['', '### 본문', '']
        for section in lesson['sections']:
            lines += ['#### ' + section['title'], '']
            for paragraph in section['paragraphs']:
                lines += [paragraph, '']
        table = lesson['caseTable']
        escape = lambda v: str(v).replace('|', '\\|').replace('\n', '<br>')
        lines += ['### 자체 작성 사례', '', '| ' + ' | '.join(map(escape, table['columns'])) + ' |',
                  '| ' + ' | '.join('---' for _ in table['columns']) + ' |']
        lines += ['| ' + ' | '.join(map(escape, row)) + ' |' for row in table['rows']]
        lines += ['', '원본 사례 상태: `' + table['executionState'] + '`', '', '### 문제·답안·해설', '']
        for q in lesson['questions']:
            lines += ['#### ' + q['code'], '', q['prompt'], '', '**답안:** ' + q['answer'], '',
                      '**해설:** ' + q['explanation'], '', '판독 기준:', '']
            lines += ['- ' + c for c in q['answerCriteria']]
            lines += ['', '문항 ID: `' + q['id'] + '`', '']
        worksheet = lesson['worksheet']
        lines += ['### ' + worksheet['title'], ''] + ['- ' + t for t in worksheet['tasks']]
        lines += ['', '검토 기준:', ''] + ['- ' + c for c in worksheet['criteria']]
        lines += ['', '학습자 상태: NOT_OBSERVED · 점수: 미기록', '', '연결 개념:', '']
        for cid in binding['conceptIds']:
            row = next(c for c in manifest['conceptIndex'] if c['conceptId'] == cid)
            concept = selected_value(snapshot, row['sourcePointer'])
            lines += ['- ' + concept['prefLabel']['value'] + ' (`' + cid + '`): ' + concept['definition']]
        lines += ['', '출처 포인터: `' + binding['readingPointer'] + '`', '']
    if programme['repositoryPackages']:
        lines += ['## GitHub의 별도 집필 패키지', '', '같은 과정의 별도 원고다. 개념 동등성·중복 여부는 판정하지 않았다.', '']
        for p in programme['repositoryPackages']:
            # Course pages live four levels below the repository root.
            lines += ['- [' + p['packageId'] + '](../../../../' + p['path'] + ')']
    lines += ['', '전체 교재의 다른 원고와 공식 기준 연결은 후속 작업이다. 이 문서의 두 원고를 기존 모듈 수에 더하지 않는다.', '']
    return '\n'.join(lines)


def variant_markdown(result):
    lines = ['# 기존 문항 12개 문구 차이 — 판단 대기', '',
             '교재 v47과 고정된 GitHub 원고의 질문·답안·해설을 공백 정규화 후 대조했다. 문구 일치는 의미·권리·정답 승인과 다르다.', '',
             '166문항 중 세 항목 일치 154개, 하나 이상 차이 12개다. 질문 일치 157개, 답안 일치 155개, 해설 일치 154개다.', '',
             '양쪽 원문을 보존한다. 검토자·판정은 미기록이며 기존 원고를 덮어쓰지 않았다. [전체 기계 판독 대장](question-reconciliation.json)', '']
    labels = {'prompt': '질문', 'answer': '답안', 'explanation': '해설'}
    for row in result['variants']:
        lines += ['## ' + Path(row['path']).parent.name.upper() + ' ' + row['repositoryQuestionId'], '',
                  '- 원본 ID: `' + row['sourceEntityId'] + '`', '- 상태: REVIEW_REQUIRED · 검토자 없음 · 판정 없음', '']
        for key, label in labels.items():
            if row['matches'][key]:
                continue
            lines += ['### ' + label, '', '**GitHub:** ' + row['github'][key], '',
                      '**교재 v47:** ' + row['handbook'][key], '']
    return '\n'.join(lines)


def validate(root=ROOT):
    root = Path(root).resolve()
    directory = root / DIRECTORY
    errors = []
    def require(condition, code):
        if not condition:
            errors.append(code)
    try:
        manifest = read_json(directory / 'bridge.json')
        snapshot = read_json(directory / 'source-values.json')
        require(manifest['format'] == 'securitylearning.handbook-programme-bridge', 'FORMAT_INVALID')
        require(manifest['source'] == snapshot['source'] and manifest['source']['versionId'] == 47,
                'SOURCE_IDENTITY_INVALID')
        require(sha256((directory / 'source-values.json').read_bytes()) == manifest['sourceValuesSha256'], 'SOURCE_SNAPSHOT_CHANGED')
        pointers = [r['pointer'] for r in snapshot['records']]
        require(len(pointers) == len(set(pointers)) == 224, 'SOURCE_RECORDS_INVALID')
        for record in snapshot['records']:
            require(record['valueSha256'] == value_sha(record['value']), 'SOURCE_VALUE_CHANGED')
            for obj in walk(record['value']):
                for key, expected in [('canonicalId', None), ('rightsStatus', 'UNKNOWN'),
                                      ('publicationDecision', 'HOLD')]:
                    if key in obj:
                        require(obj[key] == expected, 'SOURCE_REVIEW_OR_RIGHTS_CHANGED')
                if 'reviewState' in obj:
                    require(obj['reviewState'] in ('NOT_REVIEWED', 'PROPOSED'), 'SOURCE_REVIEW_OR_RIGHTS_CHANGED')
        for key in ['canonicalWrites', 'officialMappingApprovals', 'expertApprovals', 'rightsApprovals',
                    'learnerEvidenceWrites', 'newTeachingExecutions']:
            require(manifest[key] == 0, 'AUTHORITY_BOUNDARY_INVALID')
        require(manifest['publicationDecision'] == 'HOLD' and manifest['rightsStatus'] == 'UNKNOWN'
                and manifest['publishable'] is False, 'PUBLICATION_BOUNDARY_INVALID')
        require(manifest['reviewAdapter'] == {
            'sourceReviewState': 'NOT_REVIEWED', 'bindingReviewState': 'PROPOSED',
            'meaning': 'Source values remain unchanged. PROPOSED describes only this editorial audience binding; no approval conversion.'},
            'REVIEW_ADAPTER_CHANGED')
        registry = safe_path(root, manifest['registry']['path'])
        require(git_sha(registry.read_bytes()) == manifest['registry']['blobSha'], 'REGISTRY_CHANGED')
        status_pin = manifest['statusSource']
        status_file = safe_path(root, status_pin['path'])
        require(git_sha(status_file.read_bytes()) == status_pin['blobSha'], 'STATUS_INPUT_CHANGED')
        status = read_json(status_file)
        programmes = manifest['programmes']
        require(len(programmes) == 7 and {p['programmeId']: p['type'] for p in programmes} == PROGRAMMES, 'PROGRAMME_SET_INVALID')
        bindings = manifest['readingBindings']
        require(len(bindings) == 14 and len({b['readingId'] for b in bindings}) == 14, 'READING_SET_INVALID')
        expected_bindings = []
        for layer in LAYERS:
            group = selected_value(snapshot, '/' + layer)
            require(group['officialCoverageApproved'] is False and group['canonicalWrites'] == 0
                    and group['officialMappingPromotions'] == 0, 'SOURCE_AUTHORITY_INVALID')
            for i, lesson in enumerate(group['lessons']):
                ref = group['programmeReferences'][lesson['programmeReferenceIndex']] if layer == LAYERS[0] else lesson['programmeReference']
                expected_bindings.append({'readingId': lesson['id'], 'readingPointer': '/' + layer + '/lessons/' + str(i),
                    'programmeId': ref['existingProgrammeId'], 'programmeType': ref['kind'], 'bindingKind': 'EDITORIAL_AUDIENCE_ONLY',
                    'relationState': 'PROPOSED', 'canonicalRelationId': None, 'officialCriterionVersion': None,
                    'objectiveIds': lesson['objectiveIds'], 'questionIds': [q['id'] for q in lesson['questions']],
                    'conceptIds': lesson['conceptIds'], 'sourceUnitId': lesson['sourceUnitId']})
                require(lesson['sourceUnitId'] in [p['assetId'] for p in lesson['sourcePins']], 'SOURCE_UNIT_UNBOUND')
                for pin in lesson['sourcePins']:
                    value = selected_value(snapshot, pin['sourcePointer'])
                    require(value['id'] == pin['assetId'] and value_sha(value) == pin['sourceValueSha256'], 'SOURCE_PIN_INVALID')
                objectives = {o['id']: o for o in lesson['learningObjectives']}
                questions = {q['id']: q for q in lesson['questions']}
                require(set(lesson['objectiveIds']) == set(objectives), 'OBJECTIVE_SET_INVALID')
                for oid, o in objectives.items():
                    require(bool(o['questionIds']) and set(o['questionIds']) <= set(questions), 'QUESTION_TARGET_INVALID')
                    for qid in o['questionIds']:
                        require(oid in questions[qid]['objectiveIds'], 'OBJECTIVE_RECIPROCITY_INVALID')
                for qid, q in questions.items():
                    require(bool(q['objectiveIds']) and set(q['objectiveIds']) <= set(objectives), 'OBJECTIVE_TARGET_INVALID')
                    for oid in q['objectiveIds']:
                        require(qid in objectives[oid]['questionIds'], 'QUESTION_RECIPROCITY_INVALID')
                w = lesson['worksheet']
                require(w['learnerState'] == w['learnerCompletion'] == 'NOT_OBSERVED'
                        and w['learnerAnswer'] is None and w['score'] is None, 'LEARNER_EVIDENCE_INVALID')
        require(bindings == expected_bindings, 'AUDIENCE_BINDING_CHANGED')
        expected_concepts = {}
        for b in expected_bindings:
            for cid in b['conceptIds']:
                row = expected_concepts.setdefault(cid, {'readingIds': [], 'programmeIds': []})
                row['readingIds'].append(b['readingId'])
                if b['programmeId'] not in row['programmeIds']:
                    row['programmeIds'].append(b['programmeId'])
        require(len(manifest['conceptIndex']) == len(expected_concepts) == 20 and
                {c['conceptId'] for c in manifest['conceptIndex']} == set(expected_concepts), 'CONCEPT_INDEX_INVALID')
        for c in manifest['conceptIndex']:
            require(selected_value(snapshot, c['sourcePointer'])['id'] == c['conceptId'], 'CONCEPT_TARGET_INVALID')
            require({k: c[k] for k in ('readingIds', 'programmeIds')} == expected_concepts[c['conceptId']], 'CONCEPT_INDEX_INVALID')
        all_packages = []
        for programme in programmes:
            pid = programme['programmeId']
            source_programme = next(p for p in status['programmes'] if p['programmeId'] == pid)
            require(all(programme[k] == source_programme[k] for k in ['nameKo', 'type', 'uiCourseId']), 'PROGRAMME_IDENTITY_INVALID')
            require(programme['complete'] is False and programme['overallSyllabusProgressPercent'] is None
                    and programme['officialCriterionVersion'] is None, 'COVERAGE_CLAIM_INVALID')
            require(programme['readingIds'] == [b['readingId'] for b in bindings if b['programmeId'] == pid]
                    and len(programme['readingIds']) == 2, 'PROGRAMME_READING_INDEX_INVALID')
            require(len(programme['repositoryPackages']) == source_programme['authoringPackagesInCurrentTree'], 'PACKAGE_COUNT_INVALID')
            for pin in programme['repositoryPackages']:
                p = safe_path(root, pin['path'])
                require(git_sha(p.read_bytes()) == pin['blobSha'], 'PACKAGE_INPUT_CHANGED')
                package = read_json(p)
                require(package['packageId'] == pin['packageId'] and package['programme']['id'] == pid
                        and package['programme']['type'] == programme['type'], 'PACKAGE_AUDIENCE_INVALID')
                require(package['publishable'] is False and package['publicationDecision'] == 'HOLD', 'PACKAGE_PUBLICATION_INVALID')
                all_packages.append(pin['path'])
            page = directory / 'courses' / (programme['uiCourseId'] + '.ko.md')
            require(page.read_text(encoding='utf-8') == course_markdown(programme, manifest, snapshot), 'RENDERED_COURSE_CHANGED')
        require(len(all_packages) == len(set(all_packages)) == 4, 'PACKAGE_SET_INVALID')
        require(len(manifest['practiceFiles']) == len({p['path'] for p in manifest['practiceFiles']}) == 17, 'PRACTICE_SET_INVALID')
        candidate_index = read_json(root / 'content/CANDIDATE_MODULE_INDEX.json')
        expected_modules = ['content/' + m['files']['metadata']['path'] for m in candidate_index['modules']]
        for programme in programmes:
            require(programme['candidateModulePaths'] == (sorted(expected_modules) if programme['programmeId'] ==
                    'cred:info_process_engineer' else []), 'CANDIDATE_MODULE_INDEX_INVALID')
        require({p['path'] for p in manifest['practiceFiles']} ==
                {'content/' + m['files']['practice']['path'] for m in candidate_index['modules']}, 'PRACTICE_SET_INVALID')
        for pin in manifest['contextFiles']:
            require(sha256(safe_path(directory, pin['path']).read_bytes()) == pin['sha256'], 'CONTEXT_FILE_CHANGED')
        receipt = directory / 'domain-shell-execution-validation.json'
        domain = selected_value(snapshot, '/' + LAYERS[1])
        require(sha256(receipt.read_bytes()) == domain['shellExecutionReceiptSha256'], 'HISTORICAL_RECEIPT_CHANGED')
        require(sha256((directory / 'seven-track-source-snapshot.json').read_bytes()) ==
                selected_value(snapshot, '/' + LAYERS[0])['sourceSnapshotSha256'], 'PROGRAMME_SNAPSHOT_CHANGED')
        result = reconciliation(root, manifest, snapshot)
        require(read_json(directory / 'question-reconciliation.json') == result, 'RECONCILIATION_CHANGED')
        require((directory / 'QUESTION_VARIANTS.ko.md').read_text(encoding='utf-8') == variant_markdown(result), 'RENDERED_VARIANTS_CHANGED')
        require(result['counts'] == {'questions': 166, 'allFieldsMatch': 154, 'variants': 12,
                                    'promptMatches': 157, 'answerMatches': 155, 'explanationMatches': 154}, 'RECONCILIATION_COUNTS_CHANGED')
    except (KeyError, ValueError, TypeError, IndexError, OSError, StopIteration) as exc:
        errors.append(str(exc) if isinstance(exc, ValueError) else 'INVALID_OR_MISSING_INPUT:' + type(exc).__name__)
    return {'status': 'FAIL' if errors else 'PASS', 'errors': sorted(set(errors)),
            'scope': 'EDITORIAL_BRIDGE_ONLY_NOT_PUBLICATION_OR_PRODUCT_VALIDATION',
            'counts': {'programmes': 7, 'reusedReadings': 14, 'reusedQuestions': 35, 'reusedObjectives': 35,
                       'editorialConcepts': 20, 'comparedExistingQuestions': 166, 'questionVariants': 12} if not errors else {},
            'canonicalWrites': 0, 'officialMappingApprovals': 0, 'publicationDecision': 'HOLD',
            'publishable': False, 'newTeachingExecutions': 0, 'productTests': 'NOT_RUN', 'remoteCI': 'NOT_ASSESSED'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    args = parser.parse_args()
    result = validate(args.root)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
