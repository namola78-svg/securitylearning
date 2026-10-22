"""Pinned revision-3 review preparation; never grants meaning, rights or publication authority.

Default validates an entirely unfilled handoff. --allow-recorded checks record
completeness only, not reviewer identity, truth, evidence validity or approval.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
BASE_COMMIT = '7147d3f3e271ced2da7cb3ce891fbbf6933b8b8d'
HISTORY_COMMIT = '55bcbeb9c6c790c9059344828e9d11d50d6020a6'
PREFIX = 'ontology/QNET_INFO_PROCESS_ENGINEER_'
OLD = PREFIX + 'REVIEW_WORKSHEET_20261020.json'
CURRENT = PREFIX + 'REVISED_DRAFTS_20261020.json'
WORKSHEET = PREFIX + 'VERSIONED_REVIEW_WORKSHEET_20261023.json'
PINS = {
    OLD: '3b11ac1c6e9b99b4a8349caf85059ae950ac3968',
    CURRENT: '39991e71476f53247f6335194806c80c72c50789',
    PREFIX + 'CONCEPT_DRAFTS_20261020.json': '7dec2d2a4ea4c0e03d505befe46249994815b4e0',
    PREFIX + 'C01_EVIDENCE_20261021.json': 'e6b66a16858dd6a937e2faffe5da970b3d6e3b0f',
    PREFIX + 'C12_DRAFT2_BOUNDARY_REVIEW_20261021.json': 'e530a93b2fe19c96741dd41cd394f263307d17ef',
}
SECTIONS = ('conceptReviewItems', 'mappingReviewItems', 'relationReviewItems',
            'boundaryReviewItems', 'rightsReviewItems')
COUNTS = dict(zip(SECTIONS, (16, 38, 5, 3, 20)))
BOUNDARY = {
    'rightsStatus': 'UNKNOWN', 'publicationDecision': 'HOLD',
    'personalHumanApprovals': 0, 'canonicalApprovals': 0,
    'officialMappingsCreated': 0, 'reusePermissionsGranted': 0,
    'productionChanges': 0, 'canonicalWrites': 0,
}
DECISIONS = {
    'concept': ['ACCEPT_DEFINITION', 'REQUEST_REVISION', 'REQUEST_SPLIT', 'NEEDS_MORE_EVIDENCE', 'REJECT'],
    'mapping': ['RECOMMEND_MAPPING', 'REQUEST_REVISION', 'NEEDS_MORE_EVIDENCE', 'REJECT'],
    'relation': ['RECOMMEND_RELATION', 'REQUEST_REVISION', 'NEEDS_MORE_EVIDENCE', 'REJECT'],
    'boundary': ['RECOMMEND_OPTION', 'REQUEST_REVISION', 'NEEDS_MORE_EVIDENCE', 'REJECT'],
    'rights': ['UNKNOWN', 'NEEDS_MORE_EVIDENCE', 'REJECT'],
}


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def same(a, b):
    # JSON comparison keeps false distinct from 0, unlike Python equality.
    return canonical(a) == canonical(b)


def no_duplicates(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate JSON key: ' + key)
        result[key] = value
    return result


def load_json(path):
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=no_duplicates,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError('invalid JSON number: ' + x)))


def bounded_file(root, relative):
    root = Path(root).resolve()
    relative = Path(relative)
    if relative.is_absolute() or '..' in relative.parts:
        raise ValueError('unbounded input path')
    for i in range(1, len(relative.parts) + 1):
        if root.joinpath(*relative.parts[:i]).is_symlink():
            raise ValueError('symlink input is not accepted')
    path = root / relative
    if not path.resolve().is_relative_to(root) or not path.is_file():
        raise ValueError('missing or escaped input: ' + str(relative))
    return path


def pinned_inputs(root):
    result = {}
    for relative, expected in PINS.items():
        path = bounded_file(root, relative)
        data = path.read_bytes()
        actual = hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()
        if actual != expected:
            raise ValueError('PINNED_INPUT_MISMATCH: ' + relative)
        result[relative] = load_json(path)
    old, current = result[OLD], result[CURRENT]
    if {s: len(old[s]) for s in SECTIONS} != COUNTS or current['bundleRevision'] != 'revision-3':
        raise ValueError('unexpected source inventory/revision')
    if (len(current['conceptCandidates']), len(current['mappingCandidates']),
            len(current['conceptRelationCandidates'])) != (17, 38, 5):
        raise ValueError('unexpected current inventory')
    return result


def blank_review():
    return {
        'reviewerName': None, 'reviewerOrganization': None, 'reviewerExpertise': None,
        'judgmentAuthor': None, 'method': None, 'reviewedAt': None,
        'decision': None, 'rationale': None, 'evidenceReferences': [],
        'reviewScope': {'included': None, 'excluded': None, 'unresolved': None},
        'reviewedSubjectBinding': None, 'personalDirectReviewAttestation': None,
    }


def priority(kind, target, definitions):
    refs = {d['candidateId'] for d in definitions} | {target}
    reasons = []
    if refs & {'C09-A', 'C09-B', 'BR01', 'M09'}:
        reasons.append('C09_SPLIT: CR-C09 is historical; review C09-A and C09-B separately. M09 targets C09-B only; no C09-A mapping inferred.')
    if 'C01' in refs:
        reasons.append('C01_PARTIAL_EVIDENCE: B15 covers only part of constraints; platform/performance/DBMS/business-convergence coverage remains unresolved. Read C01 coverageMatrix.')
    if refs & {'C12', 'M12', 'M22'}:
        reasons.append('C12_DRAFT2_UNRESOLVED: draft-1 recommendation is historical. M12/M22 remain UNRESOLVED; edition equivalence, aliases, shell implementation and evaluation depth are unapproved.')
    return {'level': 'P0' if reasons else 'P1', 'reasons': reasons}


def make_template(root=ROOT):
    inputs = pinned_inputs(root)
    old, current = inputs[OLD], inputs[CURRENT]
    concepts = {c['candidateId']: c for c in current['conceptCandidates']}
    sources = {s['sourceId']: s for s in current['officialSources']}
    history = []
    old_by_id = {}
    for section in SECTIONS:
        for index, item in enumerate(old[section]):
            item_id = item['worksheetItemId']
            old_by_id[item_id] = item
            history.append({'worksheetItemId': item_id, 'jsonPointer': '/' + section + '/' + str(index),
                            'recordSha256': digest(item), 'currentReviewIds': []})
    historical_index = {r['worksheetItemId']: r for r in history}
    rows = []

    def add(kind, target_id, record, candidate_ids, old_id, pointer, source_records=None):
        definitions = [{k: concepts[ref][k] for k in (
            'candidateId', 'definitionRevision', 'definitionKo', 'includedScope', 'excludedScope',
            'proposedLabelKo', 'aliasCandidates')} for ref in candidate_ids]
        applicable_mappings = [m for m in current['mappingCandidates'] if m['candidateConceptRef'] in candidate_ids]
        if kind == 'mapping':
            applicable_mappings = [record]
        editions = []
        for mapping in applicable_mappings:
            editions.append({'mappingCandidateId': mapping['mappingCandidateId'],
                'source': deepcopy(sources[mapping['sourceId']]),
                'sourceLocator': deepcopy(mapping['sourceLocator']),
                'sourceSha256FromBaseline': mapping['sourceSha256FromBaseline']})
        if source_records is not None:
            editions = source_records
        subject = {'kind': kind, 'targetId': target_id, 'bundleRevision': 'revision-3',
            'bundleCommit': BASE_COMMIT, 'bundlePath': CURRENT, 'bundleBlobSha': PINS[CURRENT],
            'recordPointer': pointer, 'recordSha256': digest(record),
            'definitions': definitions, 'sourceEditions': editions,
            'recordedState': {key: deepcopy(record[key]) for key in (
                'definitionReviewState', 'mappingStage', 'matchKind', 'state',
                'expertReviewer', 'expertDecision', 'rightsStatus', 'publicationDecision',
                'definitionEvidenceLimits', 'scopeComparisonNote') if key in record},
            'recordedRecommendationStatus': record.get('revisionAssessment', {}).get('currentRecommendationStatus')}
        review_id = 'V3-' + kind.upper() + '-' + target_id
        historical_index[old_id]['currentReviewIds'].append(review_id)
        rows.append({'reviewId': review_id, 'subject': subject, 'subjectBindingSha256': digest(subject),
            'historicalItemRefs': [old_id],
            'historicalJudgmentUse': 'REFERENCE_ONLY_NOT_CURRENT_DECISION',
            'priority': priority(kind, target_id, definitions),
            'currentContextRef': {'path': CURRENT, 'jsonPointer': pointer,
                                  'meaning': 'AI_EDITORIAL_CONTEXT_NOT_HUMAN_APPROVAL'},
            'humanReview': blank_review(), 'worksheetStatus': 'OPEN',
            'canonicalApproval': None, 'rightsStatus': 'UNKNOWN', 'publicationDecision': 'HOLD'})

    for index, c in enumerate(current['conceptCandidates']):
        add('concept', c['candidateId'], c, [c['candidateId']], c['revisionProvenance']['baselineWorksheetItemId'],
            '/conceptCandidates/' + str(index))
    for index, m in enumerate(current['mappingCandidates']):
        add('mapping', m['mappingCandidateId'], m, [m['candidateConceptRef']],
            m['revisionProvenance']['baselineWorksheetItemId'], '/mappingCandidates/' + str(index))
    for index, r in enumerate(current['conceptRelationCandidates']):
        add('relation', r['relationCandidateId'], r, [r['sourceCandidateRef'], r['targetCandidateRef']],
            r['revisionProvenance']['baselineWorksheetItemId'], '/conceptRelationCandidates/' + str(index))
    for index, b in enumerate(current['boundaryProposalDisposition']):
        old_item = old_by_id[b['worksheetItemId']]
        candidates = ['C09-A', 'C09-B'] if old_item['candidateRef'] == 'C09' else [old_item['candidateRef']]
        add('boundary', b['boundaryProposalRef'], b, candidates, b['worksheetItemId'],
            '/boundaryProposalDisposition/' + str(index))
    for index, r in enumerate(current['rightsReviewItems']):
        add('rights', r['worksheetItemId'], r, [], r['worksheetItemId'], '/rightsReviewItems/' + str(index),
            [{'rightsSubjectRef': r['rightsSubjectRef'], 'workVersion': r['workVersionFromBaseline'],
              'sourceUrl': r['sourceUrl'], 'sourcePinpoint': r['sourcePinpoint']}])
    assert len(history) == 82 and len(rows) == 83 and all(h['currentReviewIds'] for h in history)
    return deepcopy({
        'format': 'QNET_VERSION_AWARE_EXPERT_REVIEW_V1', 'preparedOn': '2026-10-23',
        'timeZone': 'Asia/Seoul', 'preparedBy': 'Codex AI',
        'assignment': {'assignedReviewerName': '이기영', 'assignmentIsPersonalReview': False},
        'baseline': {'integrationCommit': BASE_COMMIT, 'historicalWorksheetCommit': HISTORY_COMMIT,
                     'pinnedInputs': PINS, 'bundleRevision': 'revision-3'},
        'historicalArchive': {'path': OLD, 'commit': HISTORY_COMMIT, 'blobSha': PINS[OLD],
            'role': 'IMMUTABLE_HISTORICAL_REFERENCE', 'items': history,
            'includes': ['82 original items', 'delegated assessments', 'historical definitions',
                         'editorial preparations', 'review assignment and completion snapshot']},
        'supportingContext': [
            {'path': PREFIX + 'C01_EVIDENCE_20261021.json', 'pointers': ['/coverageMatrix', '/definitionAssessment', '/mappingEffect'],
             'use': 'PARTIAL_TECHNICAL_EVIDENCE_NOT_WHOLE_SCOPE_APPROVAL'},
            {'path': PREFIX + 'C12_DRAFT2_BOUNDARY_REVIEW_20261021.json',
             'pointers': ['/mappingRecords', '/outstandingSemanticQuestions', '/posixBashSeparation'],
             'use': 'RECORDED_BOUNDARIES_NOT_PERSONAL_APPROVAL'},
        ],
        'decisionVocabulary': DECISIONS,
        'reviewItems': rows,
        'completionSnapshot': {'currentItems': 83, 'conceptItems': 17, 'mappingItems': 38,
            'relationItems': 5, 'boundaryItems': 3, 'rightsItems': 20, 'completedHumanReviews': 0},
        'authorityBoundary': BOUNDARY,
    })


def nonblank(value):
    return isinstance(value, str) and bool(value.strip())


def validate_review(review, row, allow_recorded, now):
    blank = blank_review()
    if same(review, blank):
        return 0
    if not allow_recorded:
        raise ValueError('NEW_JUDGMENT_MUST_REMAIN_UNWRITTEN: ' + row['reviewId'])
    if not isinstance(review, dict) or set(review) != set(blank):
        raise ValueError('unknown/missing human record fields')
    required = ('reviewerName', 'reviewerOrganization', 'reviewerExpertise',
                'judgmentAuthor', 'reviewedAt', 'rationale')
    if not all(nonblank(review[k]) for k in required):
        raise ValueError('incomplete direct review identity/time/rationale')
    if review['reviewerName'] != '이기영' or review['judgmentAuthor'] != review['reviewerName']:
        raise ValueError('assigned reviewer and actual judgment author differ')
    if review['method'] != 'HUMAN_DIRECT' or review['personalDirectReviewAttestation'] is not True:
        raise ValueError('AI/delegated assessment cannot become a direct human record')
    if review['reviewedSubjectBinding'] != row['subjectBindingSha256']:
        raise ValueError('direct review is bound to another definition/edition/target')
    if review['decision'] not in DECISIONS[row['subject']['kind']]:
        raise ValueError('unknown or authority-granting decision')
    try:
        moment = datetime.fromisoformat(review['reviewedAt'])
        if moment.tzinfo is None or moment.utcoffset() is None or moment > now:
            raise ValueError('review time must have offset and cannot be in future')
        if moment < datetime.fromisoformat('2026-10-23T00:00:00+09:00'):
            raise ValueError('historical timestamp cannot attest to this handoff')
    except (TypeError, ValueError) as exc:
        raise ValueError('invalid actual review timestamp') from exc
    scope = review['reviewScope']
    if not isinstance(scope, dict) or set(scope) != {'included', 'excluded', 'unresolved'}:
        raise ValueError('review scope is missing')
    if not all(nonblank(v) for v in scope.values()):
        raise ValueError('state included/excluded/unresolved scope explicitly')
    refs = review['evidenceReferences']
    if not isinstance(refs, list) or not refs:
        raise ValueError('direct review requires pinpoint evidence')
    for ref in refs:
        if not isinstance(ref, dict) or set(ref) != {'reference', 'pinpoint', 'reviewedScope'}:
            raise ValueError('invalid evidence reference fields')
        if not all(nonblank(v) for v in ref.values()):
            raise ValueError('empty evidence reference or scope')
    return 1


def validate(document, root=ROOT, allow_recorded=False, now=None):
    expected = make_template(root)
    now = now or datetime.now(timezone.utc)
    if not isinstance(document, dict) or set(document) != set(expected):
        raise ValueError('unknown/missing worksheet fields')
    for key in expected.keys() - {'reviewItems', 'completionSnapshot'}:
        if not same(document[key], expected[key]):
            raise ValueError('IMMUTABLE_CONTEXT_CHANGED: ' + key)
    rows = document['reviewItems']
    if not isinstance(rows, list) or len(rows) != 83:
        raise ValueError('current review inventory must be exactly 83')
    completed = 0
    for row, fixed in zip(rows, expected['reviewItems']):
        if not isinstance(row, dict) or set(row) != set(fixed):
            raise ValueError('unknown/missing current item fields')
        for key in fixed.keys() - {'humanReview'}:
            if not same(row[key], fixed[key]):
                raise ValueError('VERSION_OR_AUTHORITY_MIXUP: ' + fixed['reviewId'] + ':' + key)
        completed += validate_review(row['humanReview'], row, allow_recorded, now)
    summary = deepcopy(expected['completionSnapshot'])
    summary['completedHumanReviews'] = completed
    if not same(document['completionSnapshot'], summary):
        raise ValueError('human review completion count is not derived from complete records')
    return {'status': 'PASS', 'validationScope': 'STRUCTURE_VERSION_PROVENANCE_AND_COMPLETENESS_ONLY',
        'historicalItemsPreserved': 82, **summary,
        'reviewerIdentityVerified': False, 'evidenceTruthVerified': False,
        'wholeMeaningVerified': False, 'humanApprovalsCreatedByValidator': 0,
        'authorityBoundary': BOUNDARY}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--worksheet', type=Path)
    parser.add_argument('--allow-recorded', action='store_true', help='completeness only; no authenticity/authority')
    args = parser.parse_args(argv)
    try:
        path = args.worksheet or bounded_file(args.root, WORKSHEET)
        result = validate(load_json(path), args.root, args.allow_recorded)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, KeyError, TypeError, OverflowError) as exc:
        print('QNET_VERSIONED_REVIEW_INVALID: ' + str(exc), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
