"""Verbatim renderer function from PR116 commit 6b812eb; no approval writes."""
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
