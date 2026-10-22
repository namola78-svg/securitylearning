"""Read-only consistency checks for recorded Q-net comparison rounds.

Does not reopen Q-net, authenticate reviewers, or verify the truth of observations.
The original revision-2 validator and its exact snapshot stay independent.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import sys
from pathlib import Path
from typing import Any

try:
    from .qnet_review_validation import ROOT, CONTRACT_PATH, TEXT, NULL, INTEGER, RIGHTS, array, const, obj, load_json, schema_errors, _digest
    from .qnet_revision_validation import revision_schema, validate_revision
except ImportError:
    from qnet_review_validation import ROOT, CONTRACT_PATH, TEXT, NULL, INTEGER, RIGHTS, array, const, obj, load_json, schema_errors, _digest
    from qnet_revision_validation import revision_schema, validate_revision

DEFAULT_RECOMPARISON = ROOT / 'ontology/QNET_INFO_PROCESS_ENGINEER_REVISED_DRAFTS_20261020.json'
BASELINE_REVISION = ROOT / 'ontology/fixtures/qnet-revision2-baseline.json'
BASELINE_BLOB = '931d44d2679d738a52ab5201fcbef599a0246068'
# Pin the recorded past round and recorded checklist, not the truth of their claims.
LIMITED_HISTORY_DIGEST = '13bf82749cb97ad88c98903dc851eae1cc6f1ce0218eafc339a6791395978f0d'
VIEWER_CHECKLIST_DIGEST = 'c8c68a3eb564a2d74946846a178a98f7c1487cd9f012abc949df2cc353a3a39f'
BUNDLE_PATH = 'ontology/QNET_INFO_PROCESS_ENGINEER_REVISED_DRAFTS_20261020.json'
LIMITED_ID = 'scope-recomparison-20261020-01'
VIEWER_ID = 'official-viewer-recomparison-20261020-01'
LIMITED_STATUS = 'LIMITED_EDITORIAL_COMPARISON_COMPLETED_SOURCE_REOPEN_PENDING'
VIEWER_STATUS = 'CURRENT_OFFICIAL_VIEWER_BODY_COMPARED_EDITORIAL_DECISION'
VIEWER_MODE = 'LIVE_OFFICIAL_QNET_REPORT_VIEWER_UI'
TARGETS = {'M03', 'M08', 'M09', 'M10', 'M18', 'M20', 'M29', 'M30', 'M35', 'M36'}
OVERLAP = {'M29', 'M30', 'M35', 'M36'}
CHANGED = {'M10', 'M20'}
TECH_BINDINGS = {'C03': ['B05'], 'C08': ['B06'], 'C09-B': ['B07'], 'C10': ['B16']}
PAGES = {'qnet-info-process-engineer-2026': [1, 3, 5, 12, 20],
         'qnet-info-process-engineer-2027-2029': [1, 5, 11, 19]}
EXTRA_ROOT = ('scopeRecomparisonRounds', 'sourceBodyRecomparisonRounds', 'currentInspectionSummary')
EXTRA_ANNOTATION = ('latestLimitedComparisonRef', 'latestSourceBodyComparisonRef', 'revisedScopeComparisonMeaning')
IDENTITY = {'namedReviewer': const('이기영'), 'judgmentAuthor': const('Codex AI'),
            'method': const('AI_DELEGATED_BY_NAMED_REVIEWER'),
            'isHumanPersonalAttestation': const(False), 'isCanonicalApproval': const(False)}
STRINGS = array(TEXT)
BOOL = {'type': 'boolean'}


def exact_array(items: dict, count: int) -> dict:
    return {**array(items, count), 'maxItems': count}


def pointer(round_id: str) -> dict:
    return obj({'reviewRoundId': const(round_id), 'mappingCandidateRef': TEXT})


def validation_schema(count: int) -> dict:
    return obj({'checkedOn': const('2026-10-20'), 'checksPassed': const(count),
                'checks': exact_array(TEXT, count), 'scopeLimit': TEXT})


def comparison_schema(viewer: bool, base: dict) -> dict:
    locator = base['properties']['mappingCandidates']['items']['properties']['sourceLocator']
    origin = obj({'kind': const('CURRENT_OFFICIAL_VIEWER_BODY_READ'), 'inspectionMode': const(VIEWER_MODE),
                  'url': TEXT, 'viewerPage1Based': INTEGER, 'sourceLocatorFromBaselinePreserved': const(True),
                  'pdfByteHashBinding': const('NOT_ESTABLISHED_IN_THIS_PASS')}) if viewer else obj({
        'kind': const('PRIOR_CAPTURE_OBSERVATION_NOT_REOPENED'), 'baselineBundlePath': const(BUNDLE_PATH),
        'baselineBundleBlobSha': const(BASELINE_BLOB), 'priorScopeComparisonNote': TEXT,
        'priorDelegatedAssessmentOrigin': const('revisionProvenance.priorDelegatedAssessment')})
    fields = {
        'mappingCandidateRef': TEXT, 'candidateRef': TEXT, 'candidateDefinitionRevision': TEXT,
        'candidateDefinitionText': TEXT, 'sourceId': TEXT, 'sourceLocatorFromBaseline': locator,
        'sourceSha256FromBaseline': TEXT, 'effectiveStartInclusive': TEXT, 'effectiveEndInclusive': TEXT,
        'sourceEvidenceOrigin': origin, 'sourceObservationKo': TEXT,
        'recommendedMatchKind': {'type': 'string', 'enum': ['OVERLAPPING_SCOPE', 'UNRESOLVED']},
        'priorRecommendedMatchKind': TEXT,
        'scopeComparison': obj({'overlap': {'type': ['string', 'null']},
                                **{k: TEXT for k in ('sourceOnly', 'conceptOnly', 'unresolved')}}),
        'rationale': TEXT, 'technicalBasisIds': array(TEXT, 1), 'nextEvidenceRequired': array(TEXT, 1),
        'comparisonStatus': const(VIEWER_STATUS if viewer else LIMITED_STATUS),
        'trackedEvidenceComparisonCompleted': const(True), 'sourceBodyRecomparisonCompleted': const(viewer),
        'assessmentDecision': {'type': 'string', 'enum': ['RECOMMEND_MAPPING', 'NEEDS_MORE_EVIDENCE']},
        'epistemicKind': const('EDITORIAL_INTERPRETATION'), **IDENTITY,
        'mappingStagePreserved': const('PROPOSED'), 'currentMatchKindPreserved': const('UNRESOLVED'),
        'publicationDecision': const('HOLD'), 'recommendationChangedFromBaseline': BOOL,
    }
    if viewer:
        prior = copy.deepcopy(base['properties']['mappingCandidates']['items']['properties']['revisionAssessment'])
        prior['properties']['latestLimitedComparisonRef'] = pointer(LIMITED_ID)
        prior['required'].append('latestLimitedComparisonRef')
        fields.update(previousLimitedComparisonRoundRef=const(LIMITED_ID),
                      priorRevisionAssessmentFromBaseline=prior, priorRecommendationComparisonMeaning=TEXT,
                      notExplicitlyStatedInInspectedPassage=STRINGS, sourceContextObservations=STRINGS)
    return obj(fields)


def recompared_schema() -> dict:
    base = revision_schema(load_json(CONTRACT_PATH))
    spec = copy.deepcopy(base)
    annotation = spec['properties']['mappingCandidates']['items']['properties']['revisionAssessment']
    annotation['properties']['revisedScopeComparisonCompleted'] = BOOL
    annotation['properties'].update({
        'latestLimitedComparisonRef': pointer(LIMITED_ID),
        'latestSourceBodyComparisonRef': pointer(VIEWER_ID), 'revisedScopeComparisonMeaning': TEXT})
    common = {'checkedOn': const('2026-10-20'), 'timeZone': const('Asia/Seoul'), **IDENTITY,
              'baselineBundlePath': const(BUNDLE_PATH), **RIGHTS, 'limits': array(TEXT, 1)}
    # Two distinct shapes; the archive record cannot masquerade as a Q-net report.
    attempt = obj({'role': {'type': 'string', 'enum': ['PRESERVED_QNET_EVIDENCE_ARCHIVE', 'OFFICIAL_QNET_REPORT']},
                   'result': TEXT}, {'fileName': TEXT, 'archiveMetadataLocated': const(True),
                                    'pdfBytesAvailableForThisPass': const(False),
                                    'sourceId': TEXT, 'url': TEXT, 'bodyRead': const(False)})
    limited = obj({**common, 'reviewRoundId': const(LIMITED_ID),
        'baselineCommit': const('9930897b7061f6836cff9ca97c8070bd15f0d265'),
        'baselineBundleBlobSha': const(BASELINE_BLOB),
        'comparisonBasis': const('TRACKED_QNET_LOCATORS_AND_PRIOR_OBSERVATIONS_PLUS_RECHECKED_TECHNICAL_REFERENCES'),
        'comparisonStatus': const(LIMITED_STATUS), 'freshOfficialSourceBodyRead': const(False),
        'newOfficialSourceCapture': const(False), 'newOfficialSourceHashComputed': const(False),
        'evidenceAccessAttempts': exact_array(attempt, 3),
        'technicalReferenceRechecks': exact_array(obj({'basisId': TEXT, 'url': TEXT, 'pinpoints': array(TEXT, 1),
            'inspectionStatus': const('RELATED_BODY_PASSAGES_REREAD'), 'observationKo': TEXT, 'fileSha256': NULL}), 4),
        'records': exact_array(comparison_schema(False, base), 10),
        'summary': obj({**{k: const(v) for k, v in {
            'comparedMappingCount': 10, 'overlappingScopeEditorialRecommendations': 4,
            'unresolvedRecommendations': 6, 'priorRecommendationChangedCount': 2,
            'sourceBodyRecomparisonsCompleted': 0, 'mappingPromotions': 0, 'canonicalApprovals': 0}.items()},
            'publicationDecision': const('HOLD')}), 'validation': validation_schema(18)})
    source = obj({'sourceId': TEXT, 'reportId': INTEGER, 'url': TEXT, 'qualificationObserved': const('정보처리기사'),
        'effectiveStartInclusiveObserved': TEXT, 'effectiveEndInclusiveObserved': TEXT,
        'viewerTotalPagesObserved': INTEGER, 'inspectedViewerPages1Based': array(INTEGER, 1),
        'sourceLocatorPageRelationship': const('VIEWER_PAGE_POSITIONS_MATCH_BASELINE_PDF_LOCATORS_IN_INSPECTED_SCOPE'),
        'identityEvidence': array(TEXT, 1), 'downloadAttempt': obj({'control': TEXT,
            'result': const('DOWNLOAD_FAILED'), 'fileBytesAvailable': const(False), 'fileSha256': NULL}),
        'baselinePdfSha256ForHistoryOnly': TEXT, 'byteEqualityToBaselinePdf': const('NOT_CHECKED')})
    wording_side = obj({'sourceId': TEXT, 'viewerPage1Based': INTEGER, 'section': TEXT,
                        'performanceOrdinals': array(INTEGER, 1)})
    viewer = obj({**common, 'reviewRoundId': const(VIEWER_ID),
        'baselineCommit': const('20e5bddd787b70f14d7673076400ab1c32ba5d1a'),
        'baselineBundleBlobSha': const('fe5e1a75d38490450196e2b645269945d7d89538'),
        'previousLimitedComparisonRoundRef': const(LIMITED_ID), 'inspectionMode': const(VIEWER_MODE),
        'comparisonStatus': const(VIEWER_STATUS), 'freshOfficialSourceBodyRead': const(True),
        'newOfficialSourceFileCaptured': const(False), 'newSourceFileSha256': NULL,
        'viewerSourceRechecks': exact_array(source, 2),
        'wordingComparisons': exact_array(obj({'comparisonId': TEXT, 'old': wording_side, 'revised': wording_side,
            'method': const('OFFICIAL_VIEWER_RENDERED_TEXT_REMOVE_WHITESPACE'),
            'textEqualInInspectedBlock': const(True), 'limit': TEXT}), 2),
        'collateralObservations': exact_array(obj({'sourceId': TEXT, 'viewerPage1Based': INTEGER,
            'scope': TEXT, 'observation': TEXT, 'correctionIntent': const('UNVERIFIED'), 'createsNewMapping': const(False)}), 1),
        'records': exact_array(comparison_schema(True, base), 10),
        'summary': obj({**{k: const(v) for k, v in {
            'sourceBodyRecomparisonsCompleted': 10, 'inspectedViewerPageCount': 9,
            'overlappingScopeEditorialRecommendations': 4, 'unresolvedRecommendations': 6,
            'semanticRecommendationChangesFromPreviousLimitedRound': 0, 'newPdfFilesCaptured': 0,
            'mappingPromotions': 0, 'canonicalApprovals': 0, 'personalHumanAttestations': 0}.items()},
            'publicationDecision': const('HOLD')}), 'validation': validation_schema(24)})
    spec['properties'].update(scopeRecomparisonRounds=exact_array(limited, 1),
        sourceBodyRecomparisonRounds=exact_array(viewer, 1), currentInspectionSummary=obj({
            'latestRoundRef': const(VIEWER_ID), **{k: const(v) for k, v in {
                'officialViewerBodyReadMappings': 10, 'officialViewerPagesInspected': 9, 'newPdfFilesCaptured': 0,
                'pendingSemanticResolutionsInInspectedMappings': 6,
                'partialScopeEditorialRecommendationsInInspectedMappings': 4}.items()},
            'actualMappingStage': const('PROPOSED'), 'actualMatchKind': const('UNRESOLVED'),
            'publicationDecision': const('HOLD'), 'note': TEXT}))
    spec['required'].extend(EXTRA_ROOT)
    return spec


def validate_recomparison(data: Any, baseline_path: Path = BASELINE_REVISION) -> list[str]:
    errors = schema_errors(data, recompared_schema())
    if errors:
        return sorted(set(errors))
    raw = baseline_path.read_bytes()
    if hashlib.sha1(b'blob ' + str(len(raw)).encode('ascii') + b'\0' + raw).hexdigest() != BASELINE_BLOB:
        return ['RECOMPARISON_BASELINE_BYTES_CHANGED']
    baseline = load_json(baseline_path)
    source_errors = validate_revision(baseline)
    if source_errors:
        return ['RECOMPARISON_BASELINE_INVALID'] + source_errors

    def expect(label: str, actual: Any, expected: Any) -> None:
        if _digest(actual) != _digest(expected):
            errors.append(label + ':RECOMPARISON_BINDING_MISMATCH')

    def index(rows: list[dict], key: str, expected: set[str], label: str) -> dict:
        keys = [r[key] for r in rows]
        if len(keys) != len(expected) or set(keys) != expected:
            errors.append(label + ':RECOMPARISON_ID_SET_CHANGED')
        return {r[key]: r for r in rows}

    base_m = {r['mappingCandidateId']: r for r in baseline['mappingCandidates']}
    mappings = index(data['mappingCandidates'], 'mappingCandidateId', set(base_m), 'mappings')
    concepts = {c['candidateId']: c for c in baseline['conceptCandidates']}
    sources = {s['sourceId']: s for s in baseline['officialSources']}
    bases = {b['basisId']: b for b in baseline['technicalDefinitionReferences']}
    limited, viewer = data['scopeRecomparisonRounds'][0], data['sourceBodyRecomparisonRounds'][0]
    expect('limited.history', _digest(limited), LIMITED_HISTORY_DIGEST)
    expect('viewer.recordedChecklist', _digest(viewer['validation']), VIEWER_CHECKLIST_DIGEST)
    old_records = index(limited['records'], 'mappingCandidateRef', TARGETS, 'limited')
    current_records = index(viewer['records'], 'mappingCandidateRef', TARGETS, 'viewer')
    rechecks = index(viewer['viewerSourceRechecks'], 'sourceId', set(sources), 'sources')
    for sid, s in rechecks.items():
        if sid not in sources:
            continue
        src = sources[sid]
        for field, original in (('reportId', 'reportId'), ('url', 'url'),
            ('effectiveStartInclusiveObserved', 'effectiveStartInclusive'),
            ('effectiveEndInclusiveObserved', 'effectiveEndInclusive'), ('viewerTotalPagesObserved', 'pages'),
            ('baselinePdfSha256ForHistoryOnly', 'sha256')):
            expect(sid + '.' + field, s[field], src[original])
        expect(sid + '.pages', sorted(s['inspectedViewerPages1Based']), PAGES[sid])
    tech = index(limited['technicalReferenceRechecks'], 'basisId', {'B05', 'B06', 'B07', 'B16'}, 'technical')
    for bid, entry in tech.items():
        expect(bid + '.url', entry['url'], bases.get(bid, {}).get('url'))
    attempts = limited['evidenceAccessAttempts']
    archive = [a for a in attempts if a['role'] == 'PRESERVED_QNET_EVIDENCE_ARCHIVE']
    reports = [a for a in attempts if a['role'] == 'OFFICIAL_QNET_REPORT']
    expect('archive.shape', [sorted(a) for a in archive], [sorted(('role', 'fileName', 'archiveMetadataLocated', 'pdfBytesAvailableForThisPass', 'result'))])
    if len(archive) == 1:
        expect('archive.file', archive[0].get('fileName'), 'SecurityLearning-Qnet-Source-Verification-20261020.zip')
        expect('archive.result', archive[0]['result'], 'MATERIALIZATION_UNAVAILABLE_AND_ARCHIVE_TEXT_UNREADABLE')
    report_ids = [r.get('sourceId') for r in reports]
    if len(reports) != 2 or set(report_ids) != set(sources):
        errors.append('attempts:RECOMPARISON_ID_SET_CHANGED')
    for entry in reports:
        sid = entry.get('sourceId')
        expect('report.shape', sorted(entry), sorted(('role', 'sourceId', 'url', 'result', 'bodyRead')))
        expect('report.url', entry.get('url'), sources.get(sid, {}).get('url'))
        expect('report.result', entry['result'], 'REPORT_BODY_NOT_ACCESSIBLE_VIA_RETRIEVAL')

    for records, is_viewer in ((old_records, False), (current_records, True)):
        for mid, record in records.items():
            if mid not in TARGETS:
                continue
            mapping = base_m[mid]
            concept = concepts[mapping['candidateConceptRef']]
            for field, value in {
                'candidateRef': mapping['candidateConceptRef'], 'candidateDefinitionRevision': concept['definitionRevision'],
                'candidateDefinitionText': concept['definitionKo'], 'sourceId': mapping['sourceId'],
                'sourceLocatorFromBaseline': mapping['sourceLocator'],
                'sourceSha256FromBaseline': mapping['sourceSha256FromBaseline'],
                'effectiveStartInclusive': mapping['effectiveStartInclusive'],
                'effectiveEndInclusive': mapping['effectiveEndInclusive'],
                'technicalBasisIds': TECH_BINDINGS[concept['candidateId']],
                'recommendedMatchKind': 'OVERLAPPING_SCOPE' if mid in OVERLAP else 'UNRESOLVED',
                'assessmentDecision': 'RECOMMEND_MAPPING' if mid in OVERLAP else 'NEEDS_MORE_EVIDENCE',
                'recommendationChangedFromBaseline': False if is_viewer else mid in CHANGED,
            }.items():
                expect(mid + '.' + field, record[field], value)
            prior = old_records.get(mid, {}).get('recommendedMatchKind') if is_viewer else mapping['revisionAssessment']['baselineRecommendedMatchKind']
            expect(mid + '.priorRecommendation', record['priorRecommendedMatchKind'], prior)
            origin = record['sourceEvidenceOrigin']
            if is_viewer:
                sid = mapping['sourceId']
                expect(mid + '.viewerUrl', origin['url'], sources[sid]['url'])
                pages = rechecks.get(sid, {}).get('inspectedViewerPages1Based', [])
                if origin['viewerPage1Based'] not in pages or origin['viewerPage1Based'] not in mapping['sourceLocator']['pdfPhysicalPages']:
                    errors.append(mid + ':RECOMPARISON_PAGE_NOT_READ')
                prior_annotation = copy.deepcopy(mapping['revisionAssessment'])
                prior_annotation['latestLimitedComparisonRef'] = {'reviewRoundId': LIMITED_ID, 'mappingCandidateRef': mid}
                expect(mid + '.priorAnnotation', record['priorRevisionAssessmentFromBaseline'], prior_annotation)
                annotation = mappings.get(mid, {}).get('revisionAssessment', {})
                expected_annotation = {**mapping['revisionAssessment'],
                    'editorialDisposition': 'CURRENT_SOURCE_COMPARED_PARTIAL_SCOPE_RECOMMENDED' if mid in OVERLAP else 'CURRENT_SOURCE_COMPARED_PENDING_SEMANTIC_RESOLUTION',
                    'revisedScopeComparisonCompleted': True, 'rationale': record['rationale'],
                    'latestLimitedComparisonRef': {'reviewRoundId': LIMITED_ID, 'mappingCandidateRef': mid},
                    'latestSourceBodyComparisonRef': {'reviewRoundId': VIEWER_ID, 'mappingCandidateRef': mid},
                    'revisedScopeComparisonMeaning': annotation.get('revisedScopeComparisonMeaning')}
                expect(mid + '.currentAnnotation', annotation, expected_annotation)
            else:
                expect(mid + '.priorScope', origin['priorScopeComparisonNote'], mapping['scopeComparisonNote'])
    for mid, mapping in mappings.items():
        if mid in base_m and mid not in TARGETS:
            expect(mid + '.uninspectedAnnotation', mapping['revisionAssessment'], base_m[mid]['revisionAssessment'])

    wordings = index(viewer['wordingComparisons'], 'comparisonId', {'WC01', 'WC02'}, 'wording')
    for wid, entry in wordings.items():
        if wid not in ('WC01', 'WC02'):
            continue
        for side, sid, page in (('old', 'qnet-info-process-engineer-2026', 12 if wid == 'WC01' else 20),
                                ('revised', 'qnet-info-process-engineer-2027-2029', 11 if wid == 'WC01' else 19)):
            expect(wid + '.' + side, entry[side], {'sourceId': sid, 'viewerPage1Based': page,
                'section': '분석모델 확인하기' if wid == 'WC01' else 'SQL 응용 > 절차형 SQL 작성하기',
                'performanceOrdinals': [1, 2, 3] if wid == 'WC01' else [1]})
    collateral = viewer['collateralObservations'][0]
    expect('collateral.source', collateral['sourceId'], 'qnet-info-process-engineer-2027-2029')
    expect('collateral.page', collateral['viewerPage1Based'], 19)

    # Validate every extension before projecting back onto the original strict gate.
    projected = copy.deepcopy(data)
    for key in EXTRA_ROOT:
        projected.pop(key)
    for row in projected['mappingCandidates']:
        mid = row['mappingCandidateId']
        if mid in TARGETS:
            row['revisionAssessment'] = copy.deepcopy(base_m[mid]['revisionAssessment'])
    # Ordering is immaterial; no original content may be replaced under cover of an annotation.
    for key, value in projected.items():
        expected = baseline[key]
        if isinstance(value, list) and value and isinstance(value[0], dict):
            expect(key, sorted((_digest(v) for v in value)), sorted((_digest(v) for v in expected)))
        else:
            expect(key, value, expected)
    errors.extend(validate_revision(projected))
    return sorted(set(errors))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path', nargs='?', type=Path, default=DEFAULT_RECOMPARISON)
    parser.add_argument('--baseline', type=Path, default=BASELINE_REVISION)
    args = parser.parse_args(argv)
    try:
        errors = validate_recomparison(load_json(args.path), args.baseline)
    except (OSError, ValueError, RecursionError) as exc:
        print(f'QNET_RECORDED_SNAPSHOT_INVALID_INPUT: {exc}', file=sys.stderr)
        return 2
    if errors:
        print('\n'.join(errors), file=sys.stderr)
        return 1
    print('QNET_RECORDED_SNAPSHOT_VALID: mappings=10 pages=9 overlap=4 unresolved=6; newPdfFiles=0; personalHumanAttestations=0; canonicalApprovals=0; publication=HOLD')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
