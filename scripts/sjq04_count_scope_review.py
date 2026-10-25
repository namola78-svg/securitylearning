"""Bounded editorial reference checks; no semantic approval or source writes."""
import hashlib
import json
from pathlib import Path
import sqlite3

REPO_ROOT = Path(__file__).resolve().parents[1]
BASE = Path('content/reviews/sjq04-count-scope-20261026')
ROOT = REPO_ROOT / BASE
SOURCE_PATHS = {'AGENTS.md': 'AGENTS.md', 'inputs/source-values.json': 'content/reused/handbook-v47/sql-join/source-values.json', 'inputs/handoff.ko.md': 'content/reviews/industrial-three-reading-concepts-20261025/handoff.ko.md', 'inputs/reference-projection.json': 'content/reused/handbook-v47/sql-join/reference-projection.json', 'inputs/reader.ko.md': 'content/reused/handbook-v47/sql-join/reader.ko.md', 'inputs/display-cases.json': 'content/reused/handbook-v47/sql-join/display-cases.json', 'inputs/reconstructed-inputs.json': 'content/reused/handbook-v47/sql-join/reconstructed-inputs.json', 'inputs/reconstructed-schema.sql': 'content/reused/handbook-v47/sql-join/reconstructed-schema.sql', 'inputs/verify_reconstructed.py': 'content/reused/handbook-v47/sql-join/verify_reconstructed.py', 'inputs/manifest.json': 'content/reused/handbook-v47/sql-join/manifest.json', 'inputs/concept-review.json': 'content/reviews/industrial-three-reading-concepts-20261025/concept-review.json', 'inputs/inputs.json': 'content/reviews/industrial-three-reading-concepts-20261025/inputs.json', 'inputs/schema-engine-linux-cp312.lock': 'content/validation/schema-engine-linux-cp312.lock'}
LOCK_SHA256 = 'fca2470c47e5a7eeabbc4987516b8bbf68d59fde7ed7a0c78f0b3a4b71844e17'
QUESTION_ID = 'editorial:sql-join-question:b4894379-6274-504b-8abb-a75304d1d712'
ROWCOUNT = 'editorial:concept:412b473b-05fc-53b9-9fea-1f3b6f0591c6'
GUARDS = dict(state='PROPOSED', reviewer=None, decision=None,
              semanticEquivalenceApproved=False, canonicalRelationId=None,
              officialMappings=[], expertApproval='HOLD', officialMappingApproval='HOLD',
              rightsApproval='HOLD', rightsStatus='UNKNOWN', publicationDecision='HOLD', publishable=False)


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def source_path(root, name):
    p = root.parents[2] / SOURCE_PATHS[name] if name in SOURCE_PATHS else root / name
    require(not p.is_symlink(), 'SYMLINK_FORBIDDEN')
    return p


def read(name, root=ROOT):
    from content_integrity import strict_json
    return strict_json(source_path(root, name))


def verify_pins(root=ROOT):
    lock = root / 'inputs.json'
    require(hashlib.sha256(lock.read_bytes()).hexdigest() == LOCK_SHA256, 'INPUT_LOCK_CHANGED')
    items = read('inputs.json', root)
    for item in items:
        data = source_path(root, item['local']).read_bytes()
        require(hashlib.sha256(data).hexdigest() == item['sha256'], 'INPUT_CHANGED:' + item['local'])
        blob = hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()
        require(blob == item['gitBlobSha'], 'GIT_BLOB_CHANGED:' + item['local'])
    return len(items)


def validate_documents(source, projection, review, selected, candidates):
    records = source['records']
    lab = records[0]['value']
    q = lab['questions'][3]
    require(q['id'] == QUESTION_ID and q['code'] == 'SJQ04', 'QUESTION_ID_CHANGED')
    r09 = next(r for r in review['candidates'] if r['code'] == 'R09')
    expected_selected = dict(question=q,
        linkedConcepts=[r for r in records if r['value']['id'] in q['conceptIds']],
        linkedObjectives=[r for r in records if r['value']['id'] in q['objectiveIds']], r09=r09)
    require(selected == expected_selected, 'ORIGINAL_SNAPSHOT_MISMATCH')
    require(len(q['conceptIds']) == 3 and q['conceptIds'][0] == ROWCOUNT, 'ORIGINAL_CONCEPT_REFERENCE_CHANGED')
    require(r09['candidateKind'] == 'DISTINCTION_REQUIRED', 'R09_CLASSIFICATION_CHANGED')
    require(r09['preservedReferenceEvidence'] == dict(
        path='content/reused/handbook-v47/sql-join/source-values.json',
        pointer='/records/0/value/questions/3/conceptIds/0', value=ROWCOUNT,
        questionId=QUESTION_ID, decision='HOLD_SCOPE_REVIEW_WITHOUT_SOURCE_REPAIR'), 'R09_REFERENCE_CHANGED')
    for k in ('state', 'reviewer', 'decision', 'canonicalRelationId', 'semanticEquivalenceApproved',
              'officialMappings', 'expertApproval', 'rightsStatus', 'publicationDecision', 'publishable'):
        require(r09[k] == GUARDS[k], 'R09_APPROVAL_CHANGED:' + k)

    # All 22 preserved IDs and the 33 declared question->objective/concept/query edges.
    nodes = [dict(id=lab['id'], kind='SQLJoinLab'), dict(id=lab['worksheet']['id'], kind='Worksheet')]
    nodes += lab['questions'] + lab['queryCases'] + [r['value'] for r in records[1:]]
    ids = [n['id'] for n in nodes]
    require(len(ids) == 22 and len(set(ids)) == len(ids), 'DUPLICATE_OR_MISSING_ID')
    require(set(ids) == set(projection['preservedEditorialIds']) and len(projection['preservedEditorialIds']) == 22,
            'PRESERVED_ID_SET_CHANGED')
    node_map = {n['id']: n for n in nodes}
    query_map = {n['code']: n for n in lab['queryCases']}
    expected_edges = []
    for i, question in enumerate(lab['questions']):
        require(question['kind'] == 'Question', 'QUESTION_KIND_CHANGED')
        require(question['relationState'] == 'PROPOSED' and question['canonicalId'] is None and
                question['reviewState'] == 'NOT_REVIEWED' and question['rightsStatus'] == 'UNKNOWN' and
                question['publicationDecision'] == 'HOLD', 'SOURCE_QUESTION_STATE_CHANGED')
        for field, predicate, kind in [('objectiveIds', 'DECLARED_OBJECTIVE_REFERENCE', 'LearningObjective'),
                                       ('conceptIds', 'DECLARED_CONCEPT_REFERENCE', None),
                                       ('queryReferences', 'DECLARED_QUERY_REFERENCE', 'SQLJoinQueryCase')]:
            for j, ref in enumerate(question[field]):
                target = query_map.get(ref, {}).get('id') if field == 'queryReferences' else ref
                require(target in node_map, 'DANGLING_REFERENCE:' + str(target))
                n = node_map[target]
                if kind:
                    require(n.get('kind') == kind, 'TARGET_KIND_MISMATCH')
                else:
                    require(target.startswith('editorial:concept:') and 'definition' in n and 'code' in n,
                            'CONCEPT_TARGET_KIND_MISMATCH')
                expected_edges.append(dict(source=question['id'], predicate=predicate, target=target,
                    sourcePointer=f'/sqlJoinLab/questions/{i}/{field}/{j}', projectionState='PROPOSED',
                    canonicalRelationId=None, semanticApproval=False))
    require(len(expected_edges) == 33 and projection['projectedReferences'] == expected_edges,
            'DECLARED_REFERENCE_PROJECTION_CHANGED')
    differences = [dict(questionId=x['id'], questionCode=x['code'], readingSourceUnitId=lab['sourceUnitId'],
                       questionSourceUnitId=x['sourceUnitId'], decision='HOLD_PRESERVE_ORIGINAL_NO_OWNERSHIP_INFERENCE')
                   for x in lab['questions'] if x['sourceUnitId'] != lab['sourceUnitId']]
    require(len(differences) == 6 and projection['sourceUnitDifferences'] == differences, 'SOURCE_UNIT_HOLD_CHANGED')
    for r in records[1:]:
        n = r['value']
        require(n['canonicalId'] is None and n['reviewState'] == 'NOT_REVIEWED' and
                n['rightsStatus'] == 'UNKNOWN' and n['publicationDecision'] == 'HOLD', 'SOURCE_ENTITY_STATE_CHANGED')

    def check_guards(node):
        for k, v in GUARDS.items():
            require(k in node and node[k] == v, 'CANDIDATE_GUARD_CHANGED:' + k)
        for forbidden in ('sameAs', 'exactMatch', 'broader', 'narrower', 'canonicalId'):
            require(forbidden not in node, 'UNAPPROVED_SEMANTIC_RELATION:' + forbidden)

    check_guards(candidates)
    require(candidates['baseHead'] == 'c8fcd3ff4f49a6caca9be20e24c2b153cd5b2ddf', 'BASE_CHANGED')
    require(candidates['questionId'] == q['id'] and candidates['originalConceptIds'] == q['conceptIds'],
            'CANDIDATE_ORIGINAL_REFERENCE_CHANGED')
    require(candidates['action'] == 'REVIEW_ONLY' and candidates['applied'] is False and
            candidates['sourceEdits'] == [] and candidates['canonicalWrites'] == 0 and
            candidates['learnerEvidenceWrites'] == 0 and candidates['globalReferenceClosureVerified'] is False,
            'CANDIDATE_WOULD_APPLY_CHANGE')
    require(candidates['preservedJoinHolds'] == review['preservedJoinHolds'] and
            candidates['preservedJoinHolds']['originalFixtureBytesAvailable'] is False and
            candidates['preservedJoinHolds']['originalQueryByteIdentityVerified'] is False and
            candidates['preservedJoinHolds']['displayQueryHashesMatchingOriginalDeclarations'] == 0,
            'ORIGINAL_BYTE_HOLD_CHANGED')
    options = candidates['comparisonOptions']
    require([o['key'] for o in options] == ['A', 'B'], 'OPTIONS_CHANGED')
    require(options[0]['newConcepts'] == [] and len(options[1]['newConcepts']) == 1, 'CANDIDATE_COUNT_CHANGED')
    new = options[1]['newConcepts'][0]
    require(new['candidateKey'] == 'proposal:sjq04:count-aggregate' and new['candidateKey'] not in ids and
            new['kind'] == 'EDITORIAL_CONCEPT_CANDIDATE', 'NEW_CONCEPT_NAMESPACE_CHANGED')
    require(set(new['excludedScope']) == {'DML_AFFECTED_ROWS', 'PHYSICAL_EXECUTION_ROWS',
            'AUTHORIZATION_SUCCESS', 'BUSINESS_COMPLETION', 'DISTINCT_ENTITY_COUNT', 'OFFICIAL_EQUIVALENCE'},
            'COUNT_SCOPE_BOUNDARIES_CHANGED')
    check_guards(new)
    roles = ['CONTRAST_CONTEXT_ONLY', 'PARTIAL_NULL_CONTEXT', 'EVIDENCE_BOUNDARY_SUPPORT']
    expected_overlay = [dict(target=target, role=role, **GUARDS) for target, role in zip(q['conceptIds'], roles)]
    for option in options:
        check_guards(option)
        overlay = option['referenceOverlay']
        expected = expected_overlay if option['key'] == 'A' else [dict(target=new['candidateKey'],
                    role='DIRECT_COUNT_RULE_CANDIDATE', **GUARDS)] + expected_overlay
        require(overlay == expected, 'CANDIDATE_OVERLAY_CHANGED')
    for name in ('reviewNoteCandidate', 'clarificationCandidate', 'objectiveCandidate'):
        check_guards(candidates[name])
    require(candidates['reviewNoteCandidate']['placement'] == 'SIDECAR_ONLY' and
            candidates['reviewNoteCandidate']['questionId'] == q['id'], 'REVIEW_NOTE_TARGET_CHANGED')
    require(candidates['clarificationCandidate']['placement'] == 'SIDECAR_ONLY' and
            candidates['clarificationCandidate']['appliedToScoring'] is False, 'SCORING_CHANGED')
    require(candidates['objectiveCandidate']['replacesObjectiveId'] is None, 'OBJECTIVE_REPLACED')
    require(len(candidates['expertQuestions']) == 5 and all(x['reviewer'] is None and x['decision'] is None
            for x in candidates['expertQuestions']), 'EXPERT_DECISION_INVENTED')
    return dict(preservedIds=22, declaredQuestionReferences=33, sjq04DeclaredReferences=5,
                sourceUnitDifferencesPreserved=6, conceptReferencesPreserved=3, sourceEdits=0,
                globalReferenceClosureVerified=False, semanticApproval='HOLD')


def sql_observations(root=ROOT):
    inputs = read('inputs/reconstructed-inputs.json', root)
    cases = read('inputs/display-cases.json', root)['queries']
    require(inputs['originalFixtureBytesAvailable'] is False and
            inputs['originalFixtureByteIdentityVerified'] is False, 'ORIGINAL_FIXTURE_CLAIM_CHANGED')
    conn = sqlite3.connect(':memory:')
    try:
        conn.executescript(source_path(root, 'inputs/reconstructed-schema.sql').read_text())
        conn.executemany('INSERT INTO courses VALUES (?,?)', inputs['tables']['courses'])
        conn.executemany('INSERT INTO enrollments VALUES (?,?,?,?)', inputs['tables']['enrollments'])
        conn.commit()
        def state():
            return {t: [list(r) for r in conn.execute('SELECT * FROM ' + t + ' ORDER BY id')]
                    for t in ('courses', 'enrollments')}
        before = state()
        changes_before = conn.execute('SELECT changes()').fetchone()[0]
        total_before = conn.total_changes
        conn.execute('PRAGMA query_only=ON')
        def auth(action, a, b, *_):
            if action in (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ):
                return sqlite3.SQLITE_OK
            if action == sqlite3.SQLITE_FUNCTION and b.lower() in ('count', 'changes'):
                return sqlite3.SQLITE_OK
            return sqlite3.SQLITE_DENY
        conn.set_authorizer(auth)
        results = []
        for case in cases:
            c = conn.execute(case['displaySql'])
            rows = [list(r) for r in c]
            require([x[0] for x in c.description] == case['expectedColumns'] and rows == case['expectedRows'],
                    'DISPLAY_RESULT_MISMATCH:' + case['code'])
            results.append(dict(code=case['code'], observedRows=rows))
        observations = dict(j05=results[4]['observedRows'],
            joinInputRows=len(results[1]['observedRows']), groupedOutputRows=len(results[4]['observedRows']),
            wholeJoinCounts=list(conn.execute("SELECT COUNT(*), COUNT(e.id), COUNT(e.reviewer) FROM courses c LEFT JOIN enrollments e ON e.course_id=c.id AND e.status='ACTIVE'").fetchone()),
            emptyUngrouped=[list(r) for r in conn.execute('SELECT COUNT(*) FROM enrollments WHERE 0')],
            emptyGrouped=[list(r) for r in conn.execute('SELECT course_id,COUNT(*) FROM enrollments WHERE 0 GROUP BY course_id')],
            matchedNullable=[list(r) for r in conn.execute("SELECT COUNT(*),COUNT(id),COUNT(reviewer) FROM enrollments WHERE id='E1'")],
            duplicateReviewer=[list(r) for r in conn.execute("SELECT COUNT(reviewer),COUNT(DISTINCT reviewer) FROM (SELECT 'R1' reviewer UNION ALL SELECT 'R1')")],
            fanout=[list(r) for r in conn.execute("SELECT COUNT(e.id),COUNT(DISTINCT e.id) FROM courses c LEFT JOIN enrollments e ON e.course_id=c.id AND e.status='ACTIVE' CROSS JOIN (SELECT 1 UNION ALL SELECT 2) WHERE c.id='C1'")],
            previousDmlChanges=changes_before, changesAfterSelect=conn.execute('SELECT changes()').fetchone()[0])
        require(observations['j05'] == [['C1',2,2,1],['C2',1,0,0],['C3',1,0,0]], 'J05_CHANGED')
        require(observations['joinInputRows'] == 4 and observations['groupedOutputRows'] == 3 and
                observations['wholeJoinCounts'] == [4,2,1], 'COUNT_LEVELS_COLLAPSED')
        require(observations['emptyUngrouped'] == [[0]] and observations['emptyGrouped'] == [], 'EMPTY_COUNT_CHANGED')
        require(observations['matchedNullable'] == [[1,1,0]], 'NULLABLE_MATCH_COUNTEREXAMPLE_CHANGED')
        require(observations['duplicateReviewer'] == [[2,1]] and observations['fanout'] == [[4,2]],
                'OCCURRENCE_DISTINCT_BOUNDARY_CHANGED')
        require(state() == before and conn.total_changes == total_before and
                observations['changesAfterSelect'] == changes_before, 'SELECT_MODIFIED_DATA_OR_DML_COUNT')
        return dict(status='PASS', sqliteVersion=sqlite3.sqlite_version,
            scope='CURRENT_DISPLAY_RECONSTRUCTION_AND_NEW_SYNTHETIC_DIAGNOSTICS_ONLY',
            preservedDisplayQueries=6, newSyntheticDiagnostics=5, observations=observations,
            sourceDataUnchanged=True, originalFixtureByteIdentityVerified=False,
            originalQueryByteIdentityVerified=False, productionDatabaseUsed=False,
            persistentDatabaseCreated=False, expertApproval='HOLD', publishable=False)
    finally:
        conn.close()


def validate_schemas(root=ROOT):
    from content_schema_validation import dependencies, reject_external_refs, deny_retrieval
    from jsonschema import Draft202012Validator
    from referencing import Registry
    versions = dependencies()
    schema = read('review.schema.json', root)
    reject_external_refs(schema)
    Draft202012Validator.check_schema(schema)
    for filename, kind in [('inputs.json', 'inputs'), ('review-candidates.json', 'candidates')]:
        validator = Draft202012Validator({**schema, '$ref': '#/$defs/' + kind},
                                        registry=Registry(retrieve=deny_retrieval))
        errors = list(validator.iter_errors(read(filename, root)))
        require(not errors, 'REVIEW_SCHEMA_INVALID:' + filename)
    return dict(status='PASS', dialect='Draft202012', documents=2,
                dependencies=versions, externalSchemaRetrieval='BLOCKED')


def render_handoff(selected, candidates):
    q = selected['question']
    lines = ['# SJQ04 COUNT 계수 대상과 처리 행 수의 경계 검토', '',
        '2026-10-26 Asia/Seoul · 독립 편집 검토 후보 · 전문가/공식 매핑/권리 승인/공개 HOLD', '',
        '## 판단 범위', '',
        '수치 관찰과 개념 참조 적합성을 별도로 검토한다. 현재 표시 자료 재구성에서 C2·C3의 1·0·0은 일치한다. '
        '이를 질문·답·개념 연결의 정답 승인, 의미 동등성 또는 학습 성취로 승격하지 않는다.', '',
        '선택한 기존 정의는 NULL 문맥과 근거 범위를 일부 지원한다. 세 정의에는 COUNT(*)와 COUNT(식)의 '
        '계수 규칙이 직접 명시되지 않았다. 이 분석은 저장소 전체에 COUNT 개념이 없다는 조사 결과가 아니다.', '',
        '## 보존한 원문', '', '문항 ID: `' + q['id'] + '`', '',
        '원형 포인터: `/records/0/value/questions/3` · '
        '[기존 source-values](../../reused/handbook-v47/sql-join/source-values.json)', '']
    for key, title in [('prompt', '질문'), ('answer', '답안'), ('explanation', '해설')]:
        lines += ['### ' + title, '', q[key], '']
    lines += ['### 원래 채점 기준', ''] + ['- ' + s for s in q['answerCriteria']]
    lines += ['', '원래 conceptIds 순서:', ''] + ['- `' + s + '`' for s in q['conceptIds']]
    lines += ['', '원래 objectiveIds:', ''] + ['- `' + s + '`' for s in q['objectiveIds']]
    lines += ['', '원래 sourceUnitId: `' + q['sourceUnitId'] + '`', '',
        '## 네 가지 수량', '',
        '| 수량 | J05 문맥에서의 값과 의미 |', '| --- | --- |',
        '| 그룹별 COUNT 값 | C1=2·2·1, C2=1·0·0, C3=1·0·0. COUNT(*)는 그룹의 입력 행, COUNT(식)은 식 값이 비NULL인 발생을 센다. |',
        '| 집계 전 JOIN 결과 | 같은 FROM·ON의 입력은 4행이다. C1 매칭 2행, C2·C3의 NULL 확장 보존 행 각 1행. |',
        '| GROUP BY 후 SELECT 반환 | 과정 그룹을 나타내는 3행이다. COUNT(*) 합계 4와 구별한다. |',
        '| 명령 처리·영향 행 수 | 명령 태그·진단/API의 별도 값이다. DB·명령·API 계약을 먼저 지정해야 한다. J05가 조회한 세 집계값과 자동 동일시하지 않는다. |', '',
        'SQLite changes()는 직전 INSERT/UPDATE/DELETE의 값을 보고하며 SELECT가 갱신하지 않는다. '
        '이번 준비 데이터에서는 직전 INSERT의 1이 SELECT 뒤에도 1로 남았다. '
        'PostgreSQL 18 UPDATE 태그는 값이 달라지지 않은 매칭 행도 포함할 수 있다. PostgreSQL 서버 실행은 NOT_RUN이다.', '',
        '계수 규칙은 [SQLite COUNT](https://www.sqlite.org/lang_aggfunc.html#count), '
        'NULL 확장과 그룹 결과는 [SQLite SELECT](https://www.sqlite.org/lang_select.html), '
        '명령 카운터는 [SQLite changes](https://www.sqlite.org/c3ref/changes.html), '
        'UPDATE 태그는 [PostgreSQL 18](https://www.postgresql.org/docs/18/sql-update.html#SQL-UPDATE-OUTPUTS)을 확인했다. '
        '기술 의미 확인은 재사용 권리·공식 출제범위 승인이 아니다.', '',
        '## 개념 원형과 지원 범위', '']
    by_id = {r['value']['id']: r for r in selected['linkedConcepts']}
    assessments = [
        '처리 행 수를 값의 실제 변경·업무 성공·인가와 구분하는 대비 문맥은 지원한다. COUNT 계수·NULL 확장을 직접 정의하지 않는다.',
        'NULL 문맥을 나누는 부분 지원은 가능하다. 일반 비교·NULL 검사·DISTINCT의 정의를 집계 NULL 제외 전체로 자동 확대하지 않는다.',
        '실행·관찰·미검증 주장의 경계를 지원한다. COUNT의 산술 규칙이나 실제 오른쪽 매칭 수를 직접 정의하지 않는다.']
    for id_, assessment in zip(q['conceptIds'], assessments):
        concept = by_id[id_]['value']
        lines += ['### ' + concept['code'], '', '`' + id_ + '`', '',
                  '원래 정의: ' + concept['definition'], '', '편집 분석: ' + assessment, '']
    objective = selected['linkedObjectives'][0]['value']
    lines += ['### 연결 목표', '', '`' + objective['id'] + '`', '', objective['text'], '',
        '현재 목표는 일반 비교·IS NULL·WHERE·DISTINCT 문맥을 말하며 COUNT·GROUP BY를 명시하지 않는다. '
        '단원 문맥 지원과 집계 능력의 독립 평가를 나누어 검토한다. 기존 목표를 교체하지 않는다.', '',
        '## 질문·답·기준의 대응', '',
        '- 질문은 각 COUNT의 계수 대상을 요구한다. 세 규칙 모두를 명시적으로 채점할지는 전문가가 판단한다.',
        '- 답안은 1·0·0, NULL 확장, e.id NOT NULL을 설명한다. COUNT(e.reviewer)의 규칙을 더 명시할 필요가 있는지는 미판정이다.',
        '- 해설은 nullable 열의 0을 매칭 부재로 일반화하지 않도록 C1을 반례로 든다.',
        '- 기존 기준은 수치·보존/매칭·NOT NULL에 집중한다. reviewer 집계·최종 반환 행 수를 보충 채점할지는 미판정이며 소급 적용하지 않는다.', '',
        '## 미적용 후보 A/B', '',
        '| 안 | 충분할 수 있는 조건 | 남는 검토 |', '| --- | --- |',
        '| A: 기존 개념+주석 | 본문을 함께 읽는 입문 활동이며 참조를 문맥 안내로 사용하는 경우 | 직접 COUNT 숙달 태그로 쓰려면 정의의 직접 지원 부족과 관계 역할을 검토 |',
        '| B: 전용 편집 개념 | 개념별 검색·진단·목표 추적에 직접 COUNT 규칙이 필요한 경우 | 새 정의·목표의 필요성·경계·중복을 전문가가 판단 |', '',
        '더 좁은 편집 개념은 문항의 수업 초점이 좁다는 뜻이다. 측정 대상이 다른 S-DB-ROWCOUNT의 승인 하위 개념이라는 뜻이 아니다. '
        'sameAs/exactMatch/broader/narrower 관계를 만들지 않는다. COUNT 규칙과 JOIN NULL 확장을 하나의 응용 개념으로 다룰지 분리할지도 미판정이다.', '']
    new = candidates['comparisonOptions'][1]['newConcepts'][0]
    lines += ['### B의 정의 후보', '', '`' + new['candidateKey'] + '` · 임시 검토 키, 정규 개념 ID 아님', '',
              new['definitionKo'], ''] + ['- ' + s for s in new['scopeKo']]
    lines += ['', '### 별도 주석·질문/해설·목표 후보', '', candidates['reviewNoteCandidate']['textKo'], '',
              '질문 보충: ' + candidates['clarificationCandidate']['promptAddendumKo'], '',
              '해설 보충: ' + candidates['clarificationCandidate']['explanationAddendumKo'], '',
              '목표 후보: ' + candidates['objectiveCandidate']['textKo'], '',
              '모두 사이드카 검토 후보다. 원문·점수·채점에 적용하지 않는다.', '',
              '## 전문가 판단 항목', '']
    for item in candidates['expertQuestions']:
        lines += ['### ' + item['id'], '', item['questionKo'], '',
                  '근거 포인터: ' + ', '.join('`' + s + '`' for s in item['evidencePointers']), '',
                  '검토자 null · 판정 null.', '']
    lines += ['## 검사 범위와 기존 HOLD', '',
        '현재 검사는 22개 ID와 질문→개념/목표/조회 33개 선언 참조를 대조한다. SJQ04는 개념 3개·목표 1개·조회 1개다. '
        'sourceUnitId/reviewContentBlockIds/definitionEvidenceIds 전체의 저장소 참조 폐쇄는 승인하지 않는다.', '',
        '기존 표시 SELECT 6개 재구성 외에 빈 입력·nullable 매칭·reviewer 중복·추가 결합 증식·직전 DML 카운터 '
        '5개 합성 진단 시나리오를 구분한다. 신규 학습 문항이나 학습자 관찰로 합산하지 않는다.', '',
        '원고와 문항의 sourceUnitId 차이 6건, 원본 fixture 바이트 미확보, 표시 SQL의 원래 SHA 일치 0/6을 유지한다. '
        '현재 재구성을 원본 fixture의 바이트 동일 재실행으로 바꾸지 않는다.', '',
        'R09는 DISTINCTION_REQUIRED·PROPOSED와 원래 참조를 보존한다. 전문가/의미/공식 매핑/권리 승인/공개 HOLD, '
        'rightsStatus=UNKNOWN, publishable=false, canonicalRelationId=null, semanticEquivalenceApproved=false, '
        '검토자/판정=null, officialMappings=[]다. canonical/학습 evidence 쓰기0.', '',
        '[검토 범위·재현](README.ko.md) · [미적용 후보](review-candidates.json) · '
        '[원형 스냅샷](selected-originals.json) · [고정 입력](inputs.json)', '']
    return '\n'.join(lines)


def run(root=ROOT):
    pins = verify_pins(root)
    schema_result = validate_schemas(root)
    docs = [read(n, root) for n in ('inputs/source-values.json', 'inputs/reference-projection.json',
            'inputs/concept-review.json', 'selected-originals.json', 'review-candidates.json')]
    structure = validate_documents(*docs)
    from content_integrity import markdown_links, Checker
    from urllib.parse import urlsplit
    require((root / 'handoff.ko.md').read_text(encoding='utf-8') == render_handoff(docs[3], docs[4]), 'HANDOFF_RENDER_DRIFT')
    checker = Checker(root.parents[2])
    for filename in ('README.ko.md', 'handoff.ko.md'):
        for ref in markdown_links((root / filename).read_text(encoding='utf-8')):
            if not urlsplit(ref).scheme:
                checker.local(root, ref, root / filename, 'sjq04-review-link')
    require(not checker.errors, 'LOCAL_LINK_FAILURE:' + str(checker.errors))
    sql = sql_observations(root)
    return dict(status='PASS', pinnedFiles=pins, schemaValidation=schema_result, structure=structure, sql=sql,
                remoteCI='NOT_RUN_FOR_THIS_PACKAGE', productTests='NOT_RUN',
                expertApproval='HOLD', officialMappingApproval='HOLD', rightsStatus='UNKNOWN',
                publicationDecision='HOLD', publishable=False)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=REPO_ROOT)
    args = parser.parse_args()
    try:
        result = run(args.root.resolve() / BASE)
        code = 0
    except Exception as exc:
        result = dict(status='FAIL', errorType=type(exc).__name__, error=str(exc), publishable=False)
        code = 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(code)
