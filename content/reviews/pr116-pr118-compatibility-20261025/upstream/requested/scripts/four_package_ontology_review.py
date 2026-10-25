"""Read-only, offline review of four fixed editorial packages; never an approval gate.

Prints JSON to stdout. Does not execute teaching examples, fetch sources, write IDs,
change packages, or use a database. Review outputs are separate from runtime DTOs.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

REVIEW = Path('content/reviews/four-package-ontology-20261025')
PACKAGES = {
    'content/drafts/isms-p-auditor/control-evidence/learning-package.json': ('cred:isms_p_auditor', 120),
    'content/drafts/cppg/purpose-retention/learning-package.json': ('cred:cppg', 106),
    'content/drafts/info-sec-engineer/log-evidence/learning-package.json': ('cred:info_sec_engineer', 117),
    'content/drafts/info-sec-industrial-engineer/file-access/learning-package.json': ('cred:info_sec_industrial_engineer', 122),
}
KINDS = {'lesson': 1, 'objective': 4, 'block': 4, 'scenario-evidence': 7,
         'question': 6, 'explanation': 6, 'flashcard': 4, 'practice': 1,
         'concept': 3, 'reference': 2}
# This is an editorial inspection profile, not a new canonical relation registry.
DOMAINS = {
    'contains': ({'lesson'}, set(KINDS) - {'lesson'}),
    'targetsObjective': ({'block', 'question', 'flashcard', 'practice'}, {'objective'}),
    'usesConcept': ({'block', 'question', 'flashcard', 'practice'}, {'concept'}),
    'usesEvidence': ({'question', 'practice'}, {'scenario-evidence'}),
    'hasExplanation': ({'question'}, {'explanation'}),
    'citesTechnicalSource': ({'block'}, {'reference'}),
    'citesPrimarySource': ({'block'}, {'reference'}),
    'hasProgrammeContextSource': ({'lesson'}, {'reference'}),
}
PREREQUISITE_ORIENTATIONS = {
    ('editorial:concept:31a6769e-9eb0-5ba4-87fd-a602709a440e', 'editorial:concept:d8909e1d-1c9e-58ba-8e8a-19aab4837dcb'),
    ('editorial:concept:3179f225-5239-54fe-90d7-42c3ea1a0a64', 'editorial:concept:42bf4f7f-0de9-5c9f-8806-966acae289a4'),
}


def require(ok, code):
    if not ok:
        raise ValueError(code)


def strict_json(text):
    def pairs(items):
        d = {}
        for key, value in items:
            require(key not in d, 'DUPLICATE_JSON_KEY')
            d[key] = value
        return d
    return json.loads(text, object_pairs_hook=pairs,
                      parse_constant=lambda _: require(False, 'NONFINITE_JSON_NUMBER'))


def pointer(value, ptr):
    require(isinstance(ptr, str) and (ptr == '' or ptr.startswith('/')), 'INVALID_POINTER')
    for key in ptr.split('/')[1:]:
        key = key.replace('~1', '/').replace('~0', '~')
        if isinstance(value, list):
            require(bool(re.fullmatch(r'0|[1-9][0-9]*', key)), 'INVALID_ARRAY_POINTER')
            value = value[int(key)]
        else:
            value = value[key]
    return value


def local(root, name):
    require(isinstance(name, str) and name and not Path(name).is_absolute(), 'INVALID_PATH')
    path = root / name
    current = root
    for part in Path(name).parts:
        require(part not in {'.', '..'}, 'PATH_ESCAPE')
        current /= part
        require(not current.is_symlink(), 'SYMLINK_FORBIDDEN')
    path.resolve(strict=True).relative_to(root.resolve())
    require(path.is_file(), 'REGULAR_FILE_REQUIRED')
    return path


def held(d):
    require(d.get('rightsStatus') == 'UNKNOWN' and d.get('publicationDecision') == 'HOLD'
            and d.get('publishable') is False, 'PUBLICATION_OR_RIGHTS_ESCALATION')


def inspect_package(root, path, d, global_ids):
    programme, relation_count = PACKAGES[path]
    require(d['programme'] == {'id': programme, 'nameKo': d['programme']['nameKo'],
            'type': 'credential', 'bindingKind': 'EDITORIAL_AUDIENCE_ONLY',
            'officialCriterionVersion': None}, 'PROGRAMME_OWNERSHIP')
    held(d)
    require(d['reviewer'] is None and d['expertApproval'] == 'HOLD', 'INVENTED_APPROVAL')
    require(d['officialMappings'] == [], 'OFFICIAL_MAPPING_FORBIDDEN')
    for field in ('canonicalWrites', 'learnerEvidenceWrites', 'newRuntimeExecutions'):
        require(type(d[field]) is int and d[field] == 0, 'WRITE_OR_EXECUTION_CLAIM')
    entities = d['entities']
    by_id = {}
    for e in entities:
        require(e['id'] not in by_id and e['id'] not in global_ids, 'DUPLICATE_ENTITY_ID')
        require(e['kind'] in KINDS and e['id'].startswith('editorial:' + e['kind'] + ':'), 'ENTITY_KIND_NAMESPACE')
        by_id[e['id']] = e
        global_ids.add(e['id'])
        require(e['canonicalId'] is None and e['reviewState'] == 'PROPOSED', 'CANONICAL_OR_REVIEW_ESCALATION')
        held(e)
        loc = e['locator']
        target = local(root, str(Path(path).parent / loc['file']))
        # Entity locators must remain in their own package, including symlink checks.
        target.resolve().relative_to((root / path).parent.resolve())
        text = target.read_text(encoding='utf-8')
        if 'jsonPointer' in loc:
            require(pointer(strict_json(text), loc['jsonPointer'])['id'] == e['id'], 'ENTITY_POINTER_ID')
        else:
            anchors = re.findall(r'<a\s+id="([^"]+)"', text)
            require(anchors.count(loc['fragment']) == 1, 'MISSING_OR_DUPLICATE_ANCHOR')
    require(Counter(e['kind'] for e in entities) == KINDS, 'ENTITY_COUNTS')
    require(d['counts'] == {'entities': 38, 'relations': relation_count, 'objectives': 4,
            'blocks': 4, 'scenarioEvidence': 7, 'questions': 6, 'explanations': 6,
            'cards': 4, 'exercises': 1, 'concepts': 3, 'references': 2}, 'DECLARED_COUNTS')
    require(len({(e['kind'], e['code']) for e in entities}) == len(entities), 'DUPLICATE_LOCAL_CODE')
    edges = []
    triples = set()
    for index, edge in enumerate(d['relations']):
        s, p, t = edge['source'], edge['predicate'], edge['target']
        require(s in by_id and t in by_id, 'DANGLING_OR_CROSS_PACKAGE_EDGE')
        require(p in DOMAINS, 'UNKNOWN_EDITORIAL_PREDICATE')
        domain, range_ = DOMAINS[p]
        require(by_id[s]['kind'] in domain and by_id[t]['kind'] in range_, 'RELATION_DIRECTION_OR_TYPE')
        require(s != t and (s, p, t) not in triples, 'SELF_OR_DUPLICATE_RELATION')
        require(edge.get('state') == 'PROPOSED' and edge.get('canonicalRelationId') is None
                and edge.get('officialMapping') is False, 'RELATION_ESCALATION')
        triples.add((s, p, t))
        edges.append({'pointer': '/relations/' + str(index), **edge,
                      'sourceKind': by_id[s]['kind'], 'targetKind': by_id[t]['kind']})
    require(len(triples) == relation_count, 'RELATION_COUNTS')
    lesson = next(e['id'] for e in entities if e['kind'] == 'lesson')
    require({t for s, p, t in triples if s == lesson and p == 'contains'} == set(by_id) - {lesson}, 'LESSON_OWNERSHIP_COVERAGE')
    rights = d['assetReviewRecords']
    require(Counter(r['entityId'] for r in rights) == Counter(by_id.keys()), 'RIGHTS_OWNERSHIP_COVERAGE')
    for r in rights:
        require(r['status'] == 'UNKNOWN' and r['verificationDecision'] == 'HOLD'
                and r['reviewer'] is None and r['decision'] is None and r['rightsholder'] is None
                and r['licenseOrPermissionBasis'] is None
                and all(v is None for v in r['allowedActions'].values()), 'RIGHTS_APPROVAL_FORBIDDEN')
        require(r['publicationDecision'] == 'HOLD' and r['publishable'] is False, 'RIGHTS_PUBLICATION_FORBIDDEN')
    base = (root / path).parent
    for f in d['files']:
        require(hashlib.sha256(local(root, str(Path(path).parent / f['path'])).read_bytes()).hexdigest() == f['sha256'], 'PACKAGE_FILE_HASH')
    practice = strict_json((base / 'practice.ko.json').read_text())
    require(practice['programmeId'] == programme, 'PRACTICE_PROGRAMME_OWNERSHIP')
    held(practice)
    qs = practice['questions']
    require(Counter(q['id'] for q in qs) == Counter(e['id'] for e in entities if e['kind'] == 'question'), 'QUESTION_COVERAGE')
    by_code = {(e['kind'], e['code']): e for e in entities}
    answers = (base / 'answers.ko.md').read_text()
    traces = []
    for item in [*qs, practice['exercise']]:
        require(item['id'] in by_id and by_id[item['id']]['kind'] in {'question', 'practice'}, 'ASSESSMENT_OWNER')
        for field, pred in [('objectiveIds', 'targetsObjective'), ('conceptIds', 'usesConcept'), ('scenarioEvidenceIds', 'usesEvidence')]:
            require(item[field] and len(item[field]) == len(set(item[field])), 'EMPTY_OR_DUPLICATE_REFERENCE')
            require({t for s, p, t in triples if s == item['id'] and p == pred} == set(item[field]), 'ASSESSMENT_GRAPH_DRIFT')
        if item in qs:
            exp = by_code['explanation', item['code']]
            require({t for s, p, t in triples if s == item['id'] and p == 'hasExplanation'} == {exp['id']}, 'EXPLANATION_PAIRING')
            require(item['modelAnswer'] in answers and item['explanation'] in answers
                    and all(c in answers for c in item['answerCriteria']), 'ANSWER_TEXT_DRIFT')
            require(item['scored'] is False and item['automaticGrading'] is False, 'SCORING_ESCALATION')
        traces.append({'id': item['id'], 'code': item['code'],
                       **{k: item[k] for k in ('objectiveIds', 'conceptIds', 'scenarioEvidenceIds')},
                       'explanationId': by_code['explanation', item['code']]['id'] if item in qs else None})
    # Every objective must be taught, questioned, and practiced, independently.
    for obj in d['objectives']:
        for kind in ('block', 'question', 'practice'):
            require(any(p == 'targetsObjective' and t == obj['id'] and by_id[s]['kind'] == kind for s, p, t in triples), 'OBJECTIVE_CHAIN_GAP')
    for collection, kind in [('objectives', 'objective'), ('concepts', 'concept'), ('scenarioEvidence', 'scenario-evidence'), ('references', 'reference')]:
        require(Counter(x['id'] for x in d[collection]) == Counter(e['id'] for e in entities if e['kind'] == kind), 'DEFINITION_OWNERSHIP')
    return {'packagePath': path, 'packageId': d['packageId'], 'programme': d['programme'],
            'revision': d['revision'], 'entities': entities, 'relations': edges,
            'assessmentTraces': traces, 'predicateCounts': dict(sorted(Counter(e['predicate'] for e in edges).items()))}


def inventory(root):
    ids = set()
    return [inspect_package(root, path, strict_json(local(root, path).read_text()), ids) for path in PACKAGES]


def render_handoff(data):
    """Render both fixed definitions for human comparison; leave all decisions empty."""
    packages = {c['id']: c for c in data['packageConcepts']}
    existing = {c['key']: c for c in data['existingConcepts']}
    base_url = 'https://github.com/namola78-svg/securitylearning/blob/' + data['baseHead'] + '/'
    lines = ['# 네 패키지 의미 연결 검토표 — 양쪽 정의와 근거', '',
             '2026-10-25 Asia/Seoul · 29개 AI 편집 후보 · 사람 검토/판정 없음', '',
             '기존 편집 ID와 465개 관계는 그대로 유지한다. 아래 비교는 canonical 동일성, 공식 출제기준 매핑 또는 필수 선수의 승인이 아니다.', '',
             '범위 중첩8 · 관련성13 · 구별 유지6 · 단원 내부 선수 가설2. 기존 정의를 공유할 수 있는지는 포함/제외 범위와 각 과정의 실제 문맥을 함께 검토해야 한다.', '']

    def endpoint(key, side):
        c = packages.get(key) or existing[key]
        original = c['original']
        label = original.get('titleKo') or original.get('prefLabel', {}).get('value') or c['id']
        definition = original.get('definitionKo', original.get('definition'))
        path = c.get('packagePath', c.get('sourcePath'))
        ptr = c.get('definitionPointer', c.get('sourcePointer'))
        result = [f'### {side}: {label}', '', f"- ID: `{c['id']}`; 검토 키: `{key}`",
                  f"- 원형: [고정 파일]({base_url + path}) · `{ptr}`",
                  f"- 정의 버전: `{c['definitionVersion'] or '개별 버전 없음'}`",
                  '- 편집 과정 소속: ' + ', '.join('`' + p + '`' for p in c.get('programmeIds', [c.get('programmeId')]) if p),
                  '- 정의: ' + definition]
        if 'scopeNote' in original:
            result.append('- 범위 주석: ' + original['scopeNote'])
        for field, title in [('includedScope', '포함 범위'), ('excludedScope', '제외 범위')]:
            if field in original:
                result.append('- ' + title + ': ' + '; '.join(original[field]))
        if key in packages:
            result.append('- 개별 정의 판의 승인이 아닌 package revision이며 canonicalId=null이다.')
            result.append('- 본문·문제·카드·실습 참조: ' + ', '.join(e['kind'] + '/' + e['code'] for e in c['supportingEntities']))
            result.append('- 문맥 참고(개별 정의 전체의 직접 출처 승인이 아님): ' + '; '.join(ref['titleKo'] + ' · ' + ref['version'] + ' · ' + ref['locator'] for ref in c['contextReferences']))
        else:
            result.append('- 편집 독자/후보 배정이며 공식 과정 소유권 또는 canonical 매핑이 아니다.')
            if c['kind'] == 'HANDBOOK_EDITORIAL':
                result.append('- 출처 판: 교재 version' + str(c['sourceSnapshot']['versionId'])
                              + ' · ' + c['sourceSnapshot']['contentRevision'])
            else:
                result.append('- 고정 catalogue 원천 commit: `' + c['catalogSourceCommit'] + '`')
        return result + ['']

    for c in data['candidates']:
        lines += ['## ' + c['id'], '', '- 분류: `' + c['classification'] + '`',
                  '- 상태: PROPOSED · 검토자 null · 판정 null · 공개 HOLD',
                  '- 근거: ' + c['rationaleKo'], '- 구별할 범위: ' + c['differenceKo'],
                  '- 사람에게 필요한 판단: ' + c['reviewQuestionKo'],
                  '- 방향: `' + c['direction'] + '` · 제안 predicate: `' + (c['proposedPredicate'] or 'null') + '`', '']
        lines += endpoint(c['subject'], '주어') + endpoint(c['object'], '목적어')
    lines += ['## 검토 범위와 보류', '',
              'HOLD/UNKNOWN과 null은 승인 대기 상태다. 검토자를 지정하거나 판단을 대신 기록하지 않았다. 정식 canonical/RDF snapshot이 없으므로 기존 편집 정의와의 대조가 범위이며, 외부 원천 재조회·권리 승인·운영 반영은 수행하지 않았다.', '']
    return '\n'.join(lines)


def run(root):
    root = root.resolve()
    manifest = strict_json(local(root, str(REVIEW / 'inputs.json')).read_text())
    observed = {}
    for rec in manifest['files']:
        require(rec['path'] not in observed, 'DUPLICATE_INPUT_PIN')
        raw = local(root, rec['path']).read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        require(digest == rec['sha256'] and hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() == rec['gitBlobSha'], 'REVIEW_INPUT_CHANGED:' + rec['path'])
        observed[rec['path']] = digest
    require(set(PACKAGES) <= observed.keys(), 'MISSING_PACKAGE_PIN')
    require(len(observed) == 45, 'INPUT_PIN_COVERAGE')
    actual = inventory(root)
    expected = strict_json(local(root, str(REVIEW / 'graph-audit.json')).read_text())
    require(expected['packages'] == actual, 'GRAPH_AUDIT_DRIFT')
    review = strict_json(local(root, str(REVIEW / 'semantic-review.json')).read_text())
    require(review['reviewer'] is None and review['decision'] is None
            and review['expertApproval'] == 'HOLD', 'SEMANTIC_APPROVAL_FORBIDDEN')
    held(review)
    require(review['canonicalWrites'] == 0 and type(review['canonicalWrites']) is int
            and review['officialMappings'] == [], 'SEMANTIC_CANONICAL_WRITE_FORBIDDEN')
    concepts = {c['id']: c for p in PACKAGES for c in strict_json(local(root, p).read_text())['concepts']}
    require({x['id'] for x in review['packageConcepts']} == set(concepts)
            and len(review['packageConcepts']) == 12, 'SEMANTIC_CONCEPT_COVERAGE')
    for c in review['packageConcepts']:
        d = strict_json(local(root, c['packagePath']).read_text())
        require(c['original'] == concepts[c['id']] == pointer(d, c['definitionPointer'])
                and c['programmeId'] == d['programme']['id']
                and c['definitionVersion'] == d['revision'] and c['canonicalId'] is None,
                'PACKAGE_DEFINITION_OR_VERSION_DRIFT')
        require(c['contextReferences'] == d['references'], 'CONCEPT_SOURCE_CONTEXT_DRIFT')
        linked = {e['source'] for e in d['relations'] if e['predicate'] == 'usesConcept' and e['target'] == c['id']}
        require(c['supportingEntities'] == [e for e in d['entities'] if e['id'] in linked], 'CONCEPT_SUPPORT_DRIFT')
    pool = {c['key']: c for c in review['existingConcepts']}
    require(len(pool) == len(review['existingConcepts']) == 37, 'EXISTING_POOL_COVERAGE')
    snapshot = strict_json(local(root, 'content/bridges/handbook-v47/source-values.json').read_text())
    selected = {r['pointer']: r['value'] for r in snapshot['records']}
    catalog = strict_json(local(root, 'content/validation/ontology-catalog.json').read_text())
    bridge = strict_json(local(root, 'content/bridges/handbook-v47/bridge.json').read_text())
    registry = local(root, 'SEVEN_CREDENTIAL_ONTOLOGY.md').read_text()
    registry_ids = set(re.findall(r'\| `(cred:[a-z_]+|prog:[a-z_]+)` \|', registry))
    require(len(bridge['programmes']) == 7 and {p['programmeId'] for p in bridge['programmes']} == registry_ids,
            'SEVEN_PROGRAMME_REGISTRY')
    require(Counter(p['type'] for p in bridge['programmes']) == {'credential': 6, 'program': 1}
            and all(p['type'] == ('program' if p['programmeId'].startswith('prog:') else 'credential')
                    for p in bridge['programmes']), 'PROGRAMME_TYPE_REGISTRY')
    for p in actual:
        registered = next(x for x in bridge['programmes'] if x['programmeId'] == p['programme']['id'])
        require(any(x['path'] == p['packagePath'] and x['packageId'] == p['packageId']
                    for x in registered['repositoryPackages']), 'PACKAGE_REGISTRY_OWNERSHIP')
    require(set(pool) == {'handbook:' + x['conceptId'] for x in bridge['conceptIndex']}
            | {'catalog:' + x['candidateId'] for x in catalog['concepts']}, 'EXISTING_POOL_IDENTITIES')
    for c in review['existingConcepts']:
        original = selected[c['sourcePointer']] if c['kind'] == 'HANDBOOK_EDITORIAL' else catalog['concepts'][c['catalogIndex']]
        require(c['original'] == original, 'EXISTING_DEFINITION_DRIFT')
        if c['kind'] == 'HANDBOOK_EDITORIAL':
            idx = next(x for x in bridge['conceptIndex'] if x['conceptId'] == original['id'])
            require(c['programmeIds'] == idx['programmeIds'], 'EXISTING_MEMBERSHIP_DRIFT')
            require(c['sourceSnapshot'] == snapshot['source'] and c['definitionVersion'] is None
                    and c['key'] == 'handbook:' + original['id'], 'EXISTING_SNAPSHOT_VERSION')
        else:
            require(c['kind'] == 'PINNED_CANDIDATE' and c['definitionVersion'] == original['definitionRevision']
                    and c['programmeIds'] == ['cred:info_process_engineer']
                    and c['sourceDocuments'] == catalog['sources'] and c['sourceFiles'] == catalog['sourceFiles']
                    and c['catalogSourceCommit'] == catalog['commit']
                    and c['key'] == 'catalog:' + original['candidateId'], 'CATALOG_VERSION_OR_MEMBERSHIP')
        require(c['canonicalId'] is None, 'EXISTING_CANONICAL_ID_INVENTED')
    keys = set(concepts) | set(pool)
    candidate_ids = set()
    require(len(review['candidates']) == 29, 'REVIEW_CANDIDATE_COVERAGE')
    for c in review['candidates']:
        require(c['id'] not in candidate_ids, 'DUPLICATE_REVIEW_ID')
        candidate_ids.add(c['id'])
        require(c['subject'] in keys and c['object'] in keys and c['subject'] != c['object'], 'DANGLING_REVIEW_CANDIDATE')
        require(c['classification'] in {'OVERLAPPING_SCOPE', 'RELATED', 'PREREQUISITE', 'KEEP_DISTINCT'}, 'INVALID_CLASSIFICATION')
        require(c['state'] == 'PROPOSED' and c['canonicalRelationId'] is None
                and c['reviewer'] is None and c['decision'] is None
                and c['semanticEquivalenceApproved'] is False and c['publishable'] is False, 'CANDIDATE_ESCALATION')
        require(c['rationaleKo'] and c['differenceKo'] and c['reviewQuestionKo'], 'MISSING_SEMANTIC_REASON')
        require(c['proposedPredicate'] == ({'PREREQUISITE': 'prerequisiteOf', 'RELATED': 'related', 'OVERLAPPING_SCOPE': None, 'KEEP_DISTINCT': None}[c['classification']]), 'CANDIDATE_DIRECTION_OR_PREDICATE')
        require(c['direction'] == ('SUBJECT_PREPARES_FOR_OBJECT' if c['classification'] == 'PREREQUISITE' else 'COMPARISON_ONLY'), 'CANDIDATE_DIRECTION')
        if c['classification'] == 'PREREQUISITE':
            require((c['subject'], c['object']) in PREREQUISITE_ORIENTATIONS, 'PREREQUISITE_ORIENTATION')
    require({(c['subject'], c['object']) for c in review['candidates'] if c['classification'] == 'PREREQUISITE'} == PREREQUISITE_ORIENTATIONS, 'PREREQUISITE_CANDIDATE_COVERAGE')
    expected_pairs = {(a, b) for a in concepts for b in pool}
    require(len(review['existingScreen']) == 444 and {(x['subject'], x['object']) for x in review['existingScreen']} == expected_pairs, 'EXISTING_SCREEN_COVERAGE')
    owners = {e['id']: p['programme']['id'] for p in actual for e in p['entities']}
    cross = {tuple(sorted((a, b))) for a in concepts for b in concepts if owners[a] != owners[b]}
    require(len(review['crossProgrammeScreen']) == 54 and {tuple(sorted((x['subject'], x['object']))) for x in review['crossProgrammeScreen']} == cross, 'CROSS_SCREEN_COVERAGE')
    for rows in (review['crossProgrammeScreen'], review['existingScreen']):
        for row in rows:
            require(set(row['candidateIds']) <= candidate_ids, 'SCREEN_CANDIDATE_REFERENCE')
            for cid in row['candidateIds']:
                c = next(x for x in review['candidates'] if x['id'] == cid)
                require({row['subject'], row['object']} == {c['subject'], c['object']}, 'SCREEN_CANDIDATE_ENDPOINT')
            matches = [c['id'] for c in review['candidates'] if {row['subject'], row['object']} == {c['subject'], c['object']}]
            require(row['candidateIds'] == matches and row['screeningResult'] == ('REVIEW_CANDIDATE' if matches else 'NO_LINK_PROPOSED'), 'SCREEN_CANDIDATE_OMISSION')
    require(review['canonicalAvailability']['repositoryCanonicalOperationalRegistryAvailable'] is False
            and review['canonicalAvailability']['repositoryRdfSerializationAvailable'] is False
            and review['canonicalAvailability']['historicalExternalRdfSnapshotRevalidated'] is False
            and review['canonicalAvailability']['syntheticFixtureIdsAreNotOperational'] is True,
            'UNSUPPORTED_CANONICAL_OR_RDF_CLAIM')
    require(local(root, str(REVIEW / 'handoff.ko.md')).read_text() == render_handoff(review), 'HANDOFF_RENDER_DRIFT')
    for path, digest in observed.items():
        require(hashlib.sha256(local(root, path).read_bytes()).hexdigest() == digest, 'INPUT_CHANGED_DURING_RUN')
    return {'status': 'PASS', 'scope': 'EDITORIAL_STRUCTURE_AND_REVIEW_CANDIDATES_ONLY',
            'packages': 4, 'entities': sum(len(p['entities']) for p in actual),
            'relations': sum(len(p['relations']) for p in actual), 'packageConcepts': 12,
            'existingDefinitionRecords': 37, 'crossProgrammePairs': 54, 'existingComparisons': 444,
            'reviewCandidates': len(candidate_ids), 'inputFiles': len(observed),
            'humanReviewHandoffRows': 29,
            'semanticIdentityApprovals': 0, 'expertApproval': 'HOLD', 'rightsStatus': 'UNKNOWN',
            'publicationDecision': 'HOLD', 'canonicalWrites': 0, 'publishable': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    try:
        result, code = run(args.root), 0
    except (ValueError, KeyError, IndexError, TypeError, OSError) as exc:
        result, code = {'status': 'FAIL', 'error': str(exc), 'publishable': False}, 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return code


if __name__ == '__main__':
    raise SystemExit(main())
