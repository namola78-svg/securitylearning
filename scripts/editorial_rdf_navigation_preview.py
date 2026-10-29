"""Local-only HTML preview of a private editorial navigation JSON; never a web route."""
from __future__ import annotations

import argparse
from html import escape
import json
import re
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
AUTHORITY = {
    'expertApproval': 'HOLD', 'canonicalApproval': 'HOLD',
    'officialMappingApproval': 'HOLD', 'semanticEquivalenceApproved': False,
    'rightsStatus': 'UNKNOWN', 'publicationDecision': 'HOLD',
    'publishable': False, 'canonicalWrites': 0, 'learnerEvidenceWrites': 0,
}
FIELDS = ('nodes', 'concepts', 'objectives', 'questionExplanations', 'directLinks')


def require(test, code):
    if not test:
        raise ValueError(code)


def text(value):
    require(isinstance(value, str), 'PREVIEW_TEXT_TYPE')
    return escape(value, quote=True)


def verify(report):
    require(isinstance(report, dict) and report.get('status') == 'PRIVATE_CANDIDATE'
            and report.get('scope') == 'DIRECT_EDITORIAL_METADATA_LINKS_ONLY', 'PREVIEW_UNVERIFIED_SCOPE')
    authority = report.get('authority')
    require(isinstance(authority, dict) and all(type(authority.get(k)) is type(v)
            and authority.get(k) == v for k, v in AUTHORITY.items()), 'PREVIEW_AUTHORITY_HOLD')
    declarations = report.get('declaredReferences')
    require(isinstance(declarations, dict) and type(declarations.get('count')) is int
            and declarations['count'] == 33
            and declarations.get('role') == 'ISOLATED_NON_AUTHORITATIVE_METADATA_NOT_NAVIGATION_EDGES',
            'PREVIEW_DECLARATION_BOUNDARY')
    data, counts = report.get('navigation'), report.get('counts')
    require(isinstance(data, dict) and isinstance(counts, dict), 'PREVIEW_SCHEMA')
    require(all(isinstance(data.get(k), list) and type(counts.get(k)) is int
                and len(data[k]) == counts[k] for k in FIELDS), 'PREVIEW_COUNTS')
    nodes = {}
    for row in data['nodes']:
        require(isinstance(row, dict), 'PREVIEW_NODE_TYPE')
        ident, kind = row.get('id'), row.get('kind')
        require(isinstance(ident, str) and ident.startswith('editorial:')
                and ident not in nodes and kind in {'lesson', 'objective', 'block',
                'scenario-evidence', 'question', 'explanation', 'flashcard',
                'practice', 'concept', 'reference'}
                and isinstance(row.get('labelKo'), str) and bool(row['labelKo'].strip())
                and type(row.get('referenceOnly')) is bool, 'PREVIEW_NODE_INVALID')
        require(isinstance(row.get('sourcePath'), str) and bool(row['sourcePath'])
                and isinstance(row.get('sourcePointer'), str) and row['sourcePointer'].startswith('/')
                and isinstance(row.get('sourceValueSha256'), str)
                and re.fullmatch(r'[0-9a-f]{64}', row['sourceValueSha256']),
                'PREVIEW_NODE_PROVENANCE')
        nodes[ident] = row
    def link_ids(ids, allowed):
        require(isinstance(ids, list) and len(ids) == len(set(map(str, ids))), 'PREVIEW_LINK_DUPLICATE')
        for ident in ids:
            require(isinstance(ident, str) and ident in nodes and nodes[ident]['kind'] in allowed,
                    'PREVIEW_LINK_TARGET')
    for group, kind, fields in (
        ('concepts', 'concept', [('directObjectiveIds', {'objective'}),
                                ('directMaterialIds', {'block','question','explanation','flashcard','practice'})]),
        ('objectives', 'objective', [('directConceptIds', {'concept'}),
                                  ('directMaterialIds', {'block','question','explanation','flashcard','practice'}),
                                  ('containingLessonIds', {'lesson'})]),
        ('questionExplanations', 'question', [('directExplanationIds', {'explanation'})]),
    ):
        seen = set()
        for row in data[group]:
            ident = row.get('questionId') if group == 'questionExplanations' else row.get('id')
            require(isinstance(ident, str) and ident in nodes and nodes[ident]['kind'] == kind
                    and ident not in seen, 'PREVIEW_INDEX_TARGET')
            seen.add(ident)
            for field, allowed in fields:
                link_ids(row.get(field), allowed)
    require(len(data['concepts']) > 0 and len(data['objectives']) > 0, 'PREVIEW_EMPTY_INDEX')
    # Index rows are a complete projection of all node types, not a selective
    # allowlist. Otherwise a forged/malformed JSON could silently hide a node,
    # its links, or a question's existing explanation without changing the graph.
    for group, kind, id_key in (
        ('concepts', 'concept', 'id'),
        ('objectives', 'objective', 'id'),
        ('questionExplanations', 'question', 'questionId'),
    ):
        expected_ids = {ident for ident, node in nodes.items() if node['kind'] == kind}
        recorded_ids = {row[id_key] for row in data[group]}
        require(recorded_ids == expected_ids, 'PREVIEW_INDEX_INCOMPLETE:' + group)
    allowed = {
        'contains': ({'lesson'}, {'objective', 'block', 'scenario-evidence', 'question',
                                   'explanation', 'flashcard', 'practice', 'concept', 'reference'}),
        'usesConcept': ({'objective', 'block', 'question', 'explanation', 'flashcard', 'practice'}, {'concept'}),
        'targetsObjective': ({'block', 'question', 'explanation', 'flashcard', 'practice'}, {'objective'}),
        'hasExplanation': ({'question'}, {'explanation'}),
    }
    edges = set()
    for row in data['directLinks']:
        require(isinstance(row, dict) and row.get('predicate') in allowed,
                'PREVIEW_UNSUPPORTED_RELATION')
        source, target, predicate = row.get('source'), row.get('target'), row['predicate']
        require(isinstance(source, str) and isinstance(target, str)
                and source in nodes and target in nodes and
                nodes[source]['kind'] in allowed[predicate][0] and
                nodes[target]['kind'] in allowed[predicate][1], 'PREVIEW_RELATION_DIRECTION')
        edge = (source, predicate, target)
        require(edge not in edges, 'PREVIEW_DUPLICATE_RELATION')
        edges.add(edge)
    def exact(given, expected):
        require(sorted(given) == sorted(expected), 'PREVIEW_INDEX_EDGE_MISMATCH')
    for row in data['concepts']:
        ident = row['id']
        exact(row['directObjectiveIds'], [s for s, p, t in edges if p == 'usesConcept' and t == ident
                                         and nodes[s]['kind'] == 'objective'])
        exact(row['directMaterialIds'], [s for s, p, t in edges if p == 'usesConcept' and t == ident
                                        and nodes[s]['kind'] in {'block','question','explanation','flashcard','practice'}])
    for row in data['objectives']:
        ident = row['id']
        exact(row['directConceptIds'], [t for s, p, t in edges if p == 'usesConcept' and s == ident])
        exact(row['directMaterialIds'], [s for s, p, t in edges if p == 'targetsObjective' and t == ident])
        exact(row['containingLessonIds'], [s for s, p, t in edges if p == 'contains' and t == ident
                                           and nodes[s]['kind'] == 'lesson'])
    for row in data['questionExplanations']:
        exact(row['directExplanationIds'], [t for s, p, t in edges
                                            if p == 'hasExplanation' and s == row['questionId']])
    return data, nodes


def render(report):
    data, nodes = verify(report)
    anchors = {ident: f'n-{idx}' for idx, ident in enumerate(nodes)}
    def links(ids):
        if not ids:
            return '<p class="empty">직접 연결된 항목 없음</p>'
        return '<ul>' + ''.join('<li><a href="#' + anchors[ident] + '">' +
                                text(nodes[ident]['labelKo']) + '</a> <small>(' +
                                text(nodes[ident]['kind']) + ')</small></li>' for ident in ids) + '</ul>'
    def entry(ident, title, fields):
        node = nodes[ident]
        reference = ' · 참조 전용' if node['referenceOnly'] else ''
        body = ''.join('<section><h4>' + text(label) + '</h4>' + links(ids) + '</section>' for label, ids in fields)
        return ('<article id="' + anchors[ident] + '"><details><summary><strong>' +
                text(title) + '</strong><span> · ' + text(node['labelKo']) + reference +
                '</span></summary>' + body + '</details></article>')
    concepts = ''.join(entry(row['id'], '개념', [('직접 연결된 학습목표', row['directObjectiveIds']),
                                                  ('직접 연결된 학습 자료', row['directMaterialIds'])])
                       for row in data['concepts'])
    objectives = ''.join(entry(row['id'], '학습목표', [('직접 연결된 개념', row['directConceptIds']),
                                                       ('직접 연결된 학습 자료', row['directMaterialIds']),
                                                       ('소속 단원', row['containingLessonIds'])])
                         for row in data['objectives'])
    questions = ''.join(entry(row['questionId'], '문항', [('직접 해설', row['directExplanationIds'])])
                        for row in data['questionExplanations'] if row['directExplanationIds'])
    rendered_ids = ({row['id'] for row in data['concepts']} |
                    {row['id'] for row in data['objectives']} |
                    {row['questionId'] for row in data['questionExplanations'] if row['directExplanationIds']})
    remaining = ''.join(entry(ident, nodes[ident]['kind'], []) for ident in nodes
                        if ident not in rendered_ids)
    return '''<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex,nofollow,noarchive"><meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'; object-src 'none'">
<title>SecurityLearning · 비공개 온톨로지 탐색 후보</title>
<style>body{font:1rem/1.55 system-ui,sans-serif;max-width:70rem;margin:auto;padding:1rem;color:#171717;background:#fafafa}
nav a{margin-right:1rem}article{margin:.65rem 0;border:1px solid #bbb;border-radius:.5rem;background:white;padding:.6rem}
summary{cursor:pointer;padding:.25rem}h1,h2{line-height:1.3}a{color:#173c86}a:focus-visible,summary:focus-visible{outline:3px solid #de7800}
.notice{border-left:4px solid #555;padding:.65rem 1rem;background:#eee}.empty{color:#555}section{padding-left:1rem}small{color:#555}
</style></head><body><header><p>SecurityLearning / 로컬 파일 전용</p><h1>비공개 학습 개념·목표 탐색</h1>
<p class="notice"><strong>PROPOSED · RIGHTS UNKNOWN · PUBLICATION HOLD.</strong> 이 화면은 비공개 검토용이며 Canonical Authority, 사람 승인, 공식 매핑, 재이용 허가, 학습 성취 증거 또는 운영 공개를 뜻하지 않습니다. 기존 공개 /ontology 화면과 연결되지 않습니다.</p>
<nav aria-label="문서 내 이동"><a href="#concepts">개념</a><a href="#objectives">학습목표</a><a href="#questions">문항·해설</a><a href="#materials">기타 항목</a></nav></header>
<main><section id="concepts"><h2>개념에서 탐색</h2>''' + concepts + '''</section>
<section id="objectives"><h2>학습목표에서 탐색</h2>''' + objectives + '''</section>
<section id="questions"><h2>문항 → 해설</h2>''' + questions + '''</section>
<section id="materials"><h2>그 외 메타데이터 항목</h2>''' + remaining + '''</section></main>
<footer><p>Direct editorial links only · No inference · No network access · Local preview</p></footer></body></html>
'''


def parse_private_json(raw):
    """Reject ambiguous duplicate keys/non-JSON numbers before validating authority."""
    def unique_pairs(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, 'PREVIEW_DUPLICATE_JSON_KEY:' + key)
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=unique_pairs,
                      parse_constant=lambda value: (_ for _ in ()).throw(
                          ValueError('PREVIEW_NON_FINITE_JSON:' + value)))


def run(input_path, output_path):
    source, target = input_path.resolve(), output_path.resolve()
    require(source.is_file() and not source.is_relative_to(ROOT), 'PREVIEW_INPUT_OUTSIDE_REPO_REQUIRED')
    require(not target.exists() and not target.is_relative_to(ROOT), 'PREVIEW_OUTPUT_MUST_BE_NEW_OUTSIDE_REPO')
    report = parse_private_json(source.read_text(encoding='utf-8'))
    html = render(report)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open('x', encoding='utf-8') as out:
        out.write(html)
    return target


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', required=True, type=Path, help='Private JSON output of editorial_rdf_navigation.py')
    parser.add_argument('--output', required=True, type=Path, help='New local .html file outside repo')
    args = parser.parse_args(argv)
    try:
        path = run(args.input, args.output)
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        print('PRIVATE_PREVIEW_FAIL: ' + str(exc), file=sys.stderr)
        return 1
    print('PRIVATE_HTML_WRITTEN: ' + str(path))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
