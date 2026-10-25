"""Read-only TD07 report workbook validation; never imports or executes the teaching model."""
from __future__ import annotations
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import re
from sw_object_authorization_review import load, local, local_schema, pointer, require, sha, value_sha

PACKAGE = Path('content/drafts/sw-weakness/upload-metadata')
DIR = PACKAGE / 'report-workbook'
BASE = '49647b4bc4be84bfb191983bd942d5b3ba967ce7'
VALUES = Path('content/bridges/handbook-v47/source-values.json')


def ref(file, path):
    return str(file) + '#' + path


def resolve(root, location):
    file, fragment = location.split('#', 1)
    return pointer(load(local(root, file)), fragment)


def build(root):
    """Compose editorial examples from pinned historical values, with blank learner fields."""
    root = Path(root)
    package = load(root / PACKAGE / 'learning-package.json')
    practice = load(root / PACKAGE / 'practice.ko.json')
    scope = load(root / PACKAGE / 'source-scope.json')
    receipt = load(root / PACKAGE / 'execution.receipt.json')
    fixtures = load(root / PACKAGE / 'lab-cases.json')
    values = load(root / VALUES)
    record_index = next(i for i, r in enumerate(values['records']) if r['pointer'] == '/sevenTrackDomainContent')
    source_prefix = f'/records/{record_index}/value/lessons/6'
    original = pointer(values, source_prefix)
    require(scope['sourceCaseTable'] == original['caseTable'], 'ORIGINAL_CASE_DRIFT')
    sections = []
    for i, objective in enumerate(package['objectives']):
        objective_path = next(x for x in load(root / 'content/bridges/handbook-v47/package-extension-v7.json')['objectivePaths']
                              if x['objectiveId'] == objective['id'])
        sections.append({
            'objectiveId': objective['id'], 'objectiveCode': objective['code'], 'objectiveText': objective['text'],
            'sourceObjectivePointer': ref(VALUES, source_prefix + f'/learningObjectives/{i}'),
            'originalHandbookObjectivePointer': f'/sevenTrackDomainContent/lessons/6/learningObjectives/{i}',
            'questionIds': objective_path['question'], 'bodyBlockIds': objective_path['block'],
            'explanationIds': objective_path['explanationViaQuestion'], 'flashcardIds': objective_path['flashcard'],
            'exerciseId': practice['exercise']['id'], 'conceptIds': original['conceptIds'],
            'learnerExplanation': None,
        })
    questions = []
    for i, q in enumerate(practice['questions']):
        questions.append({
            'questionId': q['id'], 'questionCode': q['code'], 'questionPrompt': q['prompt'],
            'questionPointer': ref(PACKAGE / 'practice.ko.json', f'/questions/{i}'),
            'sourceQuestionPointer': ref(VALUES, source_prefix + f'/questions/{i}'),
            'objectiveIds': q['objectiveIds'], 'answerCriteria': q['answerCriteria'],
            'authorExampleAnswer': q['modelAnswer'], 'authorExampleExplanation': q['explanation'],
            'exampleKind': 'EDITORIAL_EXAMPLE_NOT_LEARNER_RESULT', 'learnerAnswer': None,
        })
    cases = []
    for i, row in enumerate(original['caseTable']['rows']):
        obs = receipt['observations'][i]
        fixture = fixtures['cases'][i]
        require(row[0] == obs['code'] == fixture['code'], 'CASE_ORDER_DRIFT')
        require(value_sha(obs['input']) == value_sha({k: fixture[k] for k in ['extension', 'size']}), 'CASE_INPUT_DRIFT')
        cases.append({
            'caseId': row[0], 'input': obs['input'], 'originalInputKo': row[1],
            'originalExpectedKo': row[2], 'originalSafetyNoteKo': row[3],
            'originalExecutionState': original['caseTable']['executionState'],
            'recordedSyntheticObservation': obs['observed'],
            'observationScope': 'PINNED_HISTORICAL_SYNTHETIC_METADATA_NOT_ORIGINAL_OR_UPLOAD_EXECUTION',
            'sourceCasePointer': ref(VALUES, source_prefix + f'/caseTable/rows/{i}'),
            'fixturePointer': ref(PACKAGE / 'lab-cases.json', f'/cases/{i}'),
            'receiptPointer': ref(PACKAGE / 'execution.receipt.json', f'/observations/{i}'),
            'learnerPrediction': None, 'learnerObservation': None,
        })
    fields = ['targetAndVersion', 'inputContract', 'reviewFinding', 'riskAndAssumptions',
              'observationsAndEvidence', 'unverifiedScope', 'nextVerificationPlan']
    return {
        'format': 'securitylearning.sw-td07-report-workbook', 'formatRevision': 1,
        'preparedOn': '2026-10-26', 'basePr': 128, 'baseHead': BASE,
        'programmeId': 'prog:sw_weakness_diagnostician', 'programmeType': 'program',
        'exerciseId': practice['exercise']['id'], 'sourceReadingId': original['id'],
        'contentTreatment': 'ADDITIONAL_REPORT_WRITING_AID_REUSING_EXISTING_EXERCISE_NOT_NEW_PACKAGE_OR_GRAPH',
        'inputContract': {'extension': '.pdf', 'sizeType': 'EXACT_INT_EXCLUDING_BOOL',
                          'minimumBytes': 1, 'maximumBytes': 1048576, 'automaticNormalization': False},
        'sourceWorksheetTasks': original['worksheet']['tasks'],
        'sourceWorksheetCriteria': original['worksheet']['criteria'],
        'sections': sections, 'questionPractice': questions, 'caseExamples': cases,
        'reportTemplate': {key: None for key in fields},
        'workedReport': {
            'exampleKind': 'EDITORIAL_EXAMPLE_NOT_LEARNER_RESULT',
            'targetAndVersion': 'PR #128의 TD07 고정 원고와 별도 메타데이터 모델 receipt를 대조한 편집 보고서다. 실제 업로드 서비스나 파일 바이트를 조사한 보고서가 아니다.',
            'inputContract': '확장자는 문자열 .pdf이고 size는 bool을 제외한 정확한 정수, 포함 범위 1~1048576바이트다. 문자열 숫자·bool·실수의 정수 보정과 확장자 대소문자 보정은 하지 않는다.',
            'reviewFinding': 'P1은 포함 상한의 메타데이터 허용이고 P2는 크기 초과 거절이다. P3 문자열과 P4 true는 자료형 거절이다. 이 결과는 파일 내용의 안전성이나 업로드 권한을 판단하지 않는다.',
            'riskAndAssumptions': '메타데이터 허용을 전체 안전·업로드 허가로 취급하면 미검증된 파일 내용과 주체 권한을 건너뛸 수 있다는 검토상 위험이 있다. 실제 악성 파일·무단 업로드·제품 취약점 재현은 관찰하지 않았다.',
            'observationsAndEvidence': '원본 P1~P4는 AUTHOR_EXPECTATION_NOT_EXECUTED로 보존한다. 기존 execution.receipt.json /observations/0~3의 별도 합성 모델은 P1 ALLOW/METADATA_ALLOW, P2 REJECT/SIZE_RANGE, P3·P4 REJECT/SIZE_TYPE을 기록한다. 이 워크북의 읽기 검증기는 모델을 재실행하지 않고 고정 receipt를 읽는다.',
            'unverifiedScope': '모든 사례의 fileContentSafety와 uploadAuthorization은 NOT_EVALUATED다. 실제 업로드·수신 바이트 크기/형식·파일 내용/악성 분석·신뢰된 업로드 주체 인가·저장·다운로드·HTTP·운영 DB는 NOT_RUN이고 학습자 수행은 NOT_OBSERVED다. P2 거절을 악성 판정으로 쓰지 않는다.',
            'nextVerificationPlan': '허가된 별도 시험 환경에서 실제 수신 바이트와 메타데이터의 크기 일치·형식/내용 처리 경로, 신뢰된 주체·대상 저장 위치·upload 행위의 인가, 저장 이름/위치와 다운로드 통제를 각각 확인할 계획이다. 이번 자료에서 실행 완료로 표시하지 않는다.',
        },
        'nextChecks': [
            {'topic': '실제 바이트와 파일 내용', 'plan': '실제 수신 바이트 크기와 선언 크기를 대조하고 허용 형식·내용 처리 경로를 별도 시험한다.', 'executionState': 'NOT_RUN'},
            {'topic': '업로드 권한', 'plan': '신뢰된 현재 주체·대상 저장 위치·upload 행위를 연결해 허용/거절을 확인한다. TA07의 문서 read 인가 결과를 대체 근거로 쓰지 않는다.', 'executionState': 'NOT_RUN'},
            {'topic': '저장과 다운로드', 'plan': '생성 파일명·저장 위치·접근 경로와 다운로드 통제를 별도 확인한다.', 'executionState': 'NOT_RUN'},
        ],
        'selfCheck': [{'prompt': s, 'learnerAnswer': None} for s in [
            '정확한 정수 조건에서 true·문자열·실수를 제외했는가?',
            '포함 상한 1048576과 초과 1048577을 구분했는가?',
            'P1 메타데이터 허용을 PDF 안전·업로드 허가로 바꾸지 않았는가?',
            'P2 크기 거절을 악성 판정으로 바꾸지 않았는가?',
            '원형 미실행·기존 합성 관찰·내 실행/답안·후속 계획을 구분했는가?',
            'TA07 read 인가나 C15/CAP 실행을 업로드 인가 증거로 쓰지 않았는가?',
        ]],
        'recordedExecutionEnvironment': {'python': receipt['python'], 'scope': receipt['scope'],
            'receiptPointer': str(PACKAGE / 'execution.receipt.json'),
            'receiptSha256': sha(root / PACKAGE / 'execution.receipt.json'),
            'teachingModelReexecutedByWorkbookValidator': False},
        'counts': {'objectives': 2, 'reusedUniqueQuestions': 2, 'originalCases': 4,
                   'workedReports': 1, 'newPackages': 0, 'newQuestionIds': 0, 'newGraphEntities': 0},
        'sourceReviewState': 'NOT_REVIEWED', 'bindingReviewState': 'PROPOSED',
        'learnerState': 'NOT_OBSERVED', 'learnerCompletion': 'NOT_OBSERVED', 'score': None,
        'scored': False, 'automaticGrading': False, 'canonicalWrites': 0, 'learnerEvidenceWrites': 0,
        'officialMappings': [], 'canonicalId': None, 'reviewer': None, 'decision': None,
        'officialMappingApproval': 'HOLD', 'canonicalApproval': 'HOLD', 'expertApproval': 'HOLD',
        'rightsStatus': 'UNKNOWN', 'rightsApproval': 'HOLD', 'publicationDecision': 'HOLD', 'publishable': False,
    }


LABELS = dict(zip(['targetAndVersion', 'inputContract', 'reviewFinding', 'riskAndAssumptions',
                  'observationsAndEvidence', 'unverifiedScope', 'nextVerificationPlan'],
                 ['대상·버전·범위', '입력 계약', '검토 소견', '위험과 전제', '관찰·근거·환경', '미확인 범위', '다음 확인 계획']))


def render(data):
    lines = ['# TD07 업로드 메타데이터 — 보고서 작성 워크북', '',
        '기존 TD07-EX1에 붙이는 작성 보조 자료다. 먼저 빈칸을 작성하고 편집 예시와 대조한다. 예시와 고정 합성 관찰은 학습자 답안·실행·전문가 판정이 아니다. 점수·자동 채점·수료 판정은 없다.', '',
        '[본문](../lesson.ko.md) · [기존 문제/실습](../practice.ko.json) · [해설](../answers.ko.md) · [카드](../flashcards.ko.json) · [실습 범위](../lab.ko.md) · [고정 receipt](../execution.receipt.json) · [추적 데이터](worksheet.json)', '',
        '## 먼저 고정할 계약', '',
        '`extension`은 문자열 `.pdf`, `size`는 bool을 제외한 정확한 정수이며 **1~1048576바이트를 포함**한다. 문자열·bool·실수의 자동 보정이나 확장자 대소문자 보정은 없다.', '',
        '- 원본 사례는 `AUTHOR_EXPECTATION_NOT_EXECUTED`로 유지한다.',
        '- 이 워크북 검증기는 기존 합성 receipt를 읽으며 모델을 재실행하지 않는다.',
        '- 메타데이터 허용·거절과 실제 파일 안전성·업로드 권한은 서로 다른 판단이다.', '',
        '## 기존 워크시트 과제', ''] + ['- ' + x for x in data['sourceWorksheetTasks']]
    for section in data['sections']:
        lines += ['', f'<a id="{section["objectiveCode"].lower()}"></a>',
                  '## ' + section['objectiveCode'] + ' — ' + section['objectiveText'], '',
                  '기존 목표 ID: `' + section['objectiveId'] + '`', '',
                  '**내 설명(미작성):** ____________________', '', '연결된 기존 문항: ' + ', '.join(
                      q['questionCode'] for q in data['questionPractice'] if q['questionId'] in section['questionIds'])]
    lines += ['', '## 기존 두 문항 — 내 답안을 먼저 쓰기']
    for q in data['questionPractice']:
        lines += ['', '### ' + q['questionCode'], '', q['questionPrompt'], '',
                  '재사용 문항 ID: `' + q['questionId'] + '`', '', '**내 답안(미작성):** ____________________', '',
                  '판독 기준:', ''] + ['- ' + s for s in q['answerCriteria']] + ['',
                  '<details>', '<summary>작성 후 볼 편집 예시 답안</summary>', '', q['authorExampleAnswer'], '',
                  q['authorExampleExplanation'], '', '</details>']
    lines += ['', '## 사례 비교표 — 내 예측과 관찰', '',
              '| 사례 | 메타데이터 입력 | 내 기대·이유 | 내 관찰·근거·환경 |', '| --- | --- | --- | --- |']
    for c in data['caseExamples']:
        lines += ['| ' + c['caseId'] + ' | ' + c['originalInputKo'] + ' | 미작성 | 미관찰 |']
    lines += ['', '### 대조용 편집 예시 — 원본 기대와 기존 합성 관찰', '',
              '| 사례 | 원본 기대 | 원본 실행 상태 | 고정 합성 관찰 | 실제 파일 안전성 | 업로드 권한 |',
              '| --- | --- | --- | --- | --- | --- |']
    for c in data['caseExamples']:
        o = c['recordedSyntheticObservation']
        lines += ['| ' + ' | '.join([c['caseId'], c['originalExpectedKo'], c['originalExecutionState'],
            o['metadataDecision'] + ' / ' + o['reason'], o['fileContentSafety'], o['uploadAuthorization']]) + ' |']
    lines += ['', '고정 관찰의 위치는 기존 receipt `/observations/0~3`이다. P1의 통과는 안전한 PDF·업로드 허가가 아니며 P2의 크기 거절도 악성 판정이 아니다. P3의 문자열과 P4의 bool 자료형을 보존한다. 추가 12사례나 반복 실행을 이 네 원본 사례에 더해 세지 않는다.', '',
              '## 최종 보고서 빈 양식', '', '| 항목 | 내 기록 |', '| --- | --- |']
    lines += ['| ' + title + ' | 미작성 |' for title in LABELS.values()]
    lines += ['', '## 완성 예시 — 편집 예시이며 학습자 결과가 아님']
    for field, title in LABELS.items():
        lines += ['', '**' + title + ':** ' + data['workedReport'][field]]
    lines += ['', '## 다음 확인 계획 — 실행 전 상태 유지', '', '| 대상 | 계획 | 상태 |', '| --- | --- | --- |']
    lines += ['| ' + c['topic'] + ' | ' + c['plan'] + ' | ' + c['executionState'] + ' |' for c in data['nextChecks']]
    lines += ['', '## 마지막 자기 점검', ''] + ['- ' + s['prompt'] for s in data['selfCheck']]
    lines += ['', '학습자 답안·예측·관찰·보고서 칸은 JSON에서 모두 null이다. learnerState/learnerCompletion=NOT_OBSERVED, score=null. 공식 매핑·canonical 승인·전문가·권리 승인·운영 공개 HOLD, 권리 UNKNOWN·publishable=false. SW보안약점진단원은 program이다. 새 패키지·문항 ID·온톨로지 그래프 엔티티를 추가한 것으로 세지 않는다.']
    return '\n'.join(lines) + '\n'


def validate(root):
    root = Path(root).resolve()
    require(sha(root / DIR / 'source-pins.json') == MANIFEST_SHA256, 'MANIFEST_CHANGED')
    manifest = load(root / DIR / 'source-pins.json')
    require(manifest['baseHead'] == BASE, 'BASE_DRIFT')
    before = {}
    for pin in manifest['files']:
        file = local(root, pin['path'])
        require(sha(file) == pin['sha256'], 'PARENT_INPUT_CHANGED:' + pin['path'])
        data = file.read_bytes()
        require(hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest() == pin['blobSha'], 'PARENT_BLOB_CHANGED')
        before[pin['path']] = pin['sha256']
    require(sha(root / DIR / 'worksheet.schema.json') == SCHEMA_SHA256, 'SCHEMA_CHANGED')
    deps = {}
    for line in (root / 'content/validation/schema-engine-linux-cp312.lock').read_text().splitlines():
        if not line or line.startswith('#'):
            continue
        match = re.fullmatch(r'([\w-]+)==([^ ]+) --hash=sha256:([0-9a-f]{64})', line)
        require(match is not None, 'LOCK_SYNTAX')
        name, expected, _ = match.groups()
        require(version(name) == expected, 'DEPENDENCY_VERSION:' + name)
        deps[name] = expected
    require(len(deps) == 6, 'DEPENDENCY_COUNT')
    from jsonschema import Draft202012Validator
    from referencing import Registry
    schema = load(root / DIR / 'worksheet.schema.json')
    local_schema(schema)
    Draft202012Validator.check_schema(schema)

    def deny(uri):
        raise ValueError('EXTERNAL_SCHEMA_RETRIEVAL:' + str(uri))

    actual = load(root / DIR / 'worksheet.json')
    errors = list(Draft202012Validator(schema, registry=Registry(retrieve=deny)).iter_errors(actual))
    require(not errors, 'SCHEMA_INVALID:' + ';'.join(e.message for e in errors))
    expected = build(root)
    require(value_sha(actual) == value_sha(expected), 'WORKSHEET_SOURCE_OR_SCOPE_DRIFT')
    require((root / DIR / 'workbook.ko.md').read_text() == render(expected), 'WORKBOOK_RENDER_DRIFT')
    references = 0
    for section in actual['sections']:
        source = resolve(root, section['sourceObjectivePointer'])
        require(source['id'] == section['objectiveId'] and source['code'] == section['objectiveCode'], 'OBJECTIVE_POINTER_MISMATCH')
        references += 1
    for question in actual['questionPractice']:
        source = resolve(root, question['sourceQuestionPointer'])
        package = resolve(root, question['questionPointer'])
        require(source['id'] == package['id'] == question['questionId'], 'QUESTION_POINTER_MISMATCH')
        references += 2
    for case in actual['caseExamples']:
        source = resolve(root, case['sourceCasePointer'])
        fixture = resolve(root, case['fixturePointer'])
        receipt = resolve(root, case['receiptPointer'])
        require(source[0] == fixture['code'] == receipt['code'] == case['caseId'], 'CASE_POINTER_MISMATCH')
        require(value_sha(receipt['observed']) == value_sha(case['recordedSyntheticObservation']), 'CASE_OBSERVATION_MISMATCH')
        require(value_sha(receipt['input']) == value_sha(case['input']), 'CASE_INPUT_TYPE_CHANGED')
        references += 3
    links = 0
    for file in [root / DIR / 'workbook.ko.md', root / DIR / 'README.ko.md']:
        for target in re.findall(r'(?<!!)\[[^\]]+\]\(([^)]+)\)', file.read_text()):
            if target.startswith(('https:', 'http:', '#')):
                continue
            local(root, file.parent.relative_to(root) / target.split('#')[0])
            links += 1
    for path, digest in before.items():
        require(sha(local(root, path)) == digest, 'PARENT_CHANGED_DURING_READ')
    return {'status': 'PASS', 'scope': 'READ_ONLY_TD07_WORKBOOK_AND_PINNED_HISTORICAL_OBSERVATIONS',
        'baseHead': BASE, 'schemaDocuments': 1, 'sourceFilePins': len(before), 'jsonPointersChecked': references,
        'localLinksChecked': links, 'dependencies': deps, 'counts': actual['counts'],
        'newTeachingExecutions': 0, 'sourceCaseExecutionState': 'AUTHOR_EXPECTATION_NOT_EXECUTED',
        'actualFileContentSafety': 'NOT_RUN', 'actualUploadAuthorization': 'NOT_RUN', 'actualUpload': 'NOT_RUN',
        'learnerState': 'NOT_OBSERVED', 'canonicalWrites': 0, 'learnerEvidenceWrites': 0,
        'officialMappingApproval': 'HOLD', 'canonicalApproval': 'HOLD', 'expertApproval': 'HOLD',
        'rightsApproval': 'HOLD', 'publicationDecision': 'HOLD', 'publishable': False}


MANIFEST_SHA256 = 'a178689898fec1cfcf18029eff5d3d4ee439ddebfa1e5cda92251c1200ad421f'
SCHEMA_SHA256 = 'e9d7add345988ba635afc625b83b48f0777def6fa2b6eeaffd589ea5c5dcfa12'

if __name__ == '__main__':
    try:
        print(json.dumps(validate(Path(__file__).resolve().parents[1]), ensure_ascii=False, indent=2))
    except Exception as error:
        print(json.dumps({'status': 'FAIL', 'error': str(error), 'publishable': False}, ensure_ascii=False))
        raise SystemExit(1)
