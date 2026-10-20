"""Check recorded Q-net reinspection history, without making inspection/approval claims."""
from __future__ import annotations

import copy
from typing import Any

try:
    from .qnet_review_validation import CONTRACT_PATH, TEXT, array, const, obj, load_json, schema_errors, _digest
    from .qnet_revision_validation import revision_schema, validate_revision
except ImportError:
    from qnet_review_validation import CONTRACT_PATH, TEXT, array, const, obj, load_json, schema_errors, _digest
    from qnet_revision_validation import revision_schema, validate_revision


EXTENSIONS = ('scopeRecomparisonRounds', 'sourceBodyRecomparisonRounds', 'currentInspectionSummary')


def initial_view(data: dict, contract: dict | None = None) -> dict:
    """Copy the initial revision for reuse AFTER validating all current annotations.

    This is not a validator or a sanitizer; callers must never accept its result
    as evidence that the original input passed current-reinspection checks.
    """
    contract = contract or load_json(CONTRACT_PATH)['recomparison']
    result = copy.deepcopy(data)
    for key in EXTENSIONS:
        result.pop(key, None)
    for row in result['mappingCandidates']:
        original = contract['initialMappingAssessments'].get(row['mappingCandidateId'])
        if original is not None:
            row['revisionAssessment'] = copy.deepcopy(original)
    return result


def _pinned_shape(value: Any) -> dict:
    # Lists are compared type-sensitively against pinned metadata below. Record
    # arrays are handled separately by explicit closed schemas and ID indexing.
    if isinstance(value, dict):
        return obj({k: _pinned_shape(v) for k, v in value.items()})
    if isinstance(value, list):
        return {'type': 'array'}
    return const(value)


def recomparison_schema(contracts: dict) -> dict:
    contract = contracts['recomparison']
    schema = revision_schema(contracts)
    assessment = schema['properties']['mappingCandidates']['items']['properties']['revisionAssessment']
    assessment['properties']['revisedScopeComparisonCompleted'] = {'type': 'boolean'}
    ref = obj({'reviewRoundId': TEXT, 'mappingCandidateRef': TEXT})
    assessment['properties'].update({
        'latestLimitedComparisonRef': ref, 'latestSourceBodyComparisonRef': ref,
        'revisedScopeComparisonMeaning': TEXT,
    })
    identity = {k: const(contract['liveRoundMetadata'][k]) for k in
                ('namedReviewer', 'judgmentAuthor', 'method', 'isHumanPersonalAttestation', 'isCanonicalApproval')}
    record = obj({
        'mappingCandidateRef': TEXT, 'candidateRef': TEXT, 'candidateDefinitionRevision': TEXT,
        'candidateDefinitionText': TEXT, 'sourceId': TEXT,
        'sourceLocatorFromBaseline': revision_schema(contracts)['properties']['mappingCandidates']['items']['properties']['sourceLocator'],
        'sourceSha256FromBaseline': TEXT, 'effectiveStartInclusive': TEXT, 'effectiveEndInclusive': TEXT,
        'sourceEvidenceOrigin': obj({
            'kind': const('CURRENT_OFFICIAL_VIEWER_BODY_READ'),
            'inspectionMode': const('LIVE_OFFICIAL_QNET_REPORT_VIEWER_UI'), 'url': TEXT,
            'viewerPage1Based': {'type': 'integer', 'minimum': 1},
            'sourceLocatorFromBaselinePreserved': const(True),
            'pdfByteHashBinding': const('NOT_ESTABLISHED_IN_THIS_PASS'),
        }),
        'sourceObservationKo': TEXT, 'recommendedMatchKind': TEXT, 'priorRecommendedMatchKind': TEXT,
        'scopeComparison': obj({k: {'type': ['string', 'null'], 'minLength': 1}
                                for k in ('overlap', 'sourceOnly', 'conceptOnly', 'unresolved')}),
        'rationale': TEXT, 'technicalBasisIds': array(TEXT, 1), 'nextEvidenceRequired': array(TEXT, 1),
        'comparisonStatus': const(contract['liveRoundMetadata']['comparisonStatus']),
        'trackedEvidenceComparisonCompleted': const(True), 'sourceBodyRecomparisonCompleted': const(True),
        'assessmentDecision': TEXT, 'epistemicKind': const('EDITORIAL_INTERPRETATION'), **identity,
        'mappingStagePreserved': const('PROPOSED'), 'currentMatchKindPreserved': const('UNRESOLVED'),
        'publicationDecision': const('HOLD'), 'recommendationChangedFromBaseline': const(False),
        'previousLimitedComparisonRoundRef': const(contract['limitedRoundId']),
        'priorRevisionAssessmentFromBaseline': obj({
            **revision_schema(contracts)['properties']['mappingCandidates']['items']['properties']['revisionAssessment']['properties'],
            'latestLimitedComparisonRef': ref,
        }),
        'priorRecommendationComparisonMeaning': TEXT,
        'notExplicitlyStatedInInspectedPassage': array(TEXT), 'sourceContextObservations': array(TEXT),
    })
    live_round = obj({**{k: _pinned_shape(v) for k, v in contract['liveRoundMetadata'].items()},
                      'records': array(record, 10)})
    schema['required'].extend(EXTENSIONS)
    schema['properties'].update({
        'scopeRecomparisonRounds': array({'type': 'object'}, 1),
        'sourceBodyRecomparisonRounds': array(live_round, 1),
        'currentInspectionSummary': _pinned_shape(contract['currentInspectionSummary']),
    })
    return schema


def validate_recomparison(data: Any, **baseline_paths) -> list[str]:
    """Validate the complete latest format before projecting the initial revision."""
    contracts = load_json(CONTRACT_PATH)
    contract = contracts['recomparison']
    errors = schema_errors(data, recomparison_schema(contracts))
    if errors:
        return sorted(set(errors))

    def expect(label: str, actual: Any, expected: Any) -> None:
        if _digest(actual) != _digest(expected):
            errors.append(label + ':RECOMPARISON_MISMATCH')

    expect('limitedHistory', _digest(data['scopeRecomparisonRounds'][0]), contract['limitedRoundDigest'])
    if len(data['scopeRecomparisonRounds']) != 1 or len(data['sourceBodyRecomparisonRounds']) != 1:
        errors.append('RECOMPARISON_ROUND_SET_CHANGED')
    if errors:
        return sorted(set(errors))  # Do not dereference an unverified historical object.
    limited = data['scopeRecomparisonRounds'][0]
    live = data['sourceBodyRecomparisonRounds'][0]
    expect('liveMetadata', {k: v for k, v in live.items() if k != 'records'}, contract['liveRoundMetadata'])
    expect('currentSummary', data['currentInspectionSummary'], contract['currentInspectionSummary'])
    if errors:
        return sorted(set(errors))

    mappings = {m['mappingCandidateId']: m for m in data['mappingCandidates']}
    concepts = {c['candidateId']: c for c in data['conceptCandidates']}
    prior_records = {r['mappingCandidateRef']: r for r in limited['records']}
    records = {r['mappingCandidateRef']: r for r in live['records']}
    ids = [r['mappingCandidateRef'] for r in live['records']]
    if len(ids) != 10 or len(set(ids)) != 10 or set(ids) != set(contract['recordBindings']):
        errors.append('RECOMPARISON_RECORD_ID_SET_CHANGED')
    sources = {s['sourceId']: s for s in data['officialSources']}
    viewers = {s['sourceId']: s for s in live['viewerSourceRechecks']}
    page_sets = {sid: set(v['inspectedViewerPages1Based']) for sid, v in viewers.items()}
    for mid, binding in contract['recordBindings'].items():
        record, mapping, prior = records.get(mid), mappings.get(mid), prior_records[mid]
        if record is None or mapping is None:
            errors.append(mid + ':RECOMPARISON_MISSING_MAPPING_OR_RECORD')
            continue
        cid = mapping['candidateConceptRef']
        concept = concepts.get(cid)
        if concept is None or mapping['sourceId'] not in sources or mapping['sourceId'] not in viewers:
            errors.append(mid + ':RECOMPARISON_DANGLING_REFERENCE')
            continue
        expect(mid + '.target', record['candidateRef'], cid)
        # This inspection applies to a specific definition snapshot. A later
        # definition edit requires a new round rather than inheriting completion.
        expect(mid + '.definition', record['candidateDefinitionText'], concept['definitionKo'])
        expect(mid + '.historicalDefinition', record['candidateDefinitionText'], prior['candidateDefinitionText'])
        expect(mid + '.definitionRevision', record['candidateDefinitionRevision'], concept['definitionRevision'])
        for key, origin in (('sourceId', 'sourceId'), ('sourceLocatorFromBaseline', 'sourceLocator'),
                            ('sourceSha256FromBaseline', 'sourceSha256FromBaseline'),
                            ('effectiveStartInclusive', 'effectiveStartInclusive'), ('effectiveEndInclusive', 'effectiveEndInclusive')):
            expect(mid + '.' + key, record[key], mapping[origin])
        expect(mid + '.recommendation', record['recommendedMatchKind'], binding['recommendedMatchKind'])
        expect(mid + '.priorRecommendation', record['priorRecommendedMatchKind'], prior['recommendedMatchKind'])
        expect(mid + '.technicalBasis', record['technicalBasisIds'], binding['technicalBasisIds'])
        if any(b not in concept['definitionBasisIds'] for b in record['technicalBasisIds']):
            errors.append(mid + ':RECOMPARISON_WRONG_TECHNICAL_ROLE')
        expect(mid + '.explicitScopeLimit', record['notExplicitlyStatedInInspectedPassage'], binding['notExplicitlyStatedInInspectedPassage'])
        expect(mid + '.contextCount', len(record['sourceContextObservations']), binding['contextObservationCount'])
        decision = 'RECOMMEND_MAPPING' if binding['recommendedMatchKind'] == 'OVERLAPPING_SCOPE' else 'NEEDS_MORE_EVIDENCE'
        expect(mid + '.decision', record['assessmentDecision'], decision)
        if any(record['scopeComparison'][k] is None for k in ('sourceOnly', 'conceptOnly', 'unresolved')):
            errors.append(mid + ':RECOMPARISON_SCOPE_LIMIT_REQUIRED')
        if decision == 'RECOMMEND_MAPPING' and record['scopeComparison']['overlap'] is None:
            errors.append(mid + ':RECOMPARISON_OVERLAP_REQUIRED')
        source = sources[mapping['sourceId']]
        origin = record['sourceEvidenceOrigin']
        expect(mid + '.viewerUrl', origin['url'], viewers[source['sourceId']]['url'])
        page = origin['viewerPage1Based']
        if page not in page_sets[source['sourceId']] or page not in mapping['sourceLocator']['pdfPhysicalPages']:
            errors.append(mid + ':RECOMPARISON_UNINSPECTED_PAGE')
        initial = contract['initialMappingAssessments'][mid]
        limited_ref = {'reviewRoundId': contract['limitedRoundId'], 'mappingCandidateRef': mid}
        expect(mid + '.priorAnnotation', record['priorRevisionAssessmentFromBaseline'], {**initial, 'latestLimitedComparisonRef': limited_ref})
        disposition = ('CURRENT_SOURCE_COMPARED_PARTIAL_SCOPE_RECOMMENDED' if decision == 'RECOMMEND_MAPPING'
                       else 'CURRENT_SOURCE_COMPARED_PENDING_SEMANTIC_RESOLUTION')
        current = {**initial, 'editorialDisposition': disposition, 'revisedScopeComparisonCompleted': True,
                   'rationale': record['rationale'], 'latestLimitedComparisonRef': limited_ref,
                   'revisedScopeComparisonMeaning': contract['currentAssessmentMeaning'],
                   'latestSourceBodyComparisonRef': {'reviewRoundId': live['reviewRoundId'], 'mappingCandidateRef': mid}}
        expect(mid + '.currentAnnotation', mapping['revisionAssessment'], current)
    # All current/historical annotations, including unknown fields, must pass
    # before initial_view is allowed to remove the known extensions.
    if errors:
        return sorted(set(errors))
    return validate_revision(initial_view(data, contract), **baseline_paths)
