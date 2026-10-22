"""Validate the unfilled human-review worksheet; never authenticate or create decisions."""
from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path
from typing import Any

try:
    from .qnet_review_validation import (
        CONTRACT_PATH, DEFAULT_INPUT, ROOT, TEXT, NULL, HOLD, array, const, obj,
        review_schema, schema_errors, identifier_errors, load_json, parse_json,
        validate_review, _digest,
    )
    from .qnet_supplement_validation import DEFAULT_SUPPLEMENT, validate_supplement
except ImportError:
    from qnet_review_validation import (
        CONTRACT_PATH, DEFAULT_INPUT, ROOT, TEXT, NULL, HOLD, array, const, obj,
        review_schema, schema_errors, identifier_errors, load_json, parse_json,
        validate_review, _digest,
    )
    from qnet_supplement_validation import DEFAULT_SUPPLEMENT, validate_supplement

DEFAULT_WORKSHEET = ROOT / 'ontology/QNET_INFO_PROCESS_ENGINEER_REVIEW_WORKSHEET_20261020.json'


def worksheet_schema(contract: dict) -> dict:
    strings = array(TEXT)
    status = {'worksheetStatus': const('OPEN')}
    human = obj({**{k: NULL for k in (
        'reviewerName', 'reviewerOrganization', 'reviewerExpertise', 'reviewedAt', 'decision', 'rationale',
    )}, 'evidenceReferences': {'type': 'array', 'const': []}})
    pending = {'humanReview': human, **status}
    core = review_schema()['properties']
    cprops = core['conceptCandidates']['items']['properties']
    locator = core['mappingCandidates']['items']['properties']['sourceLocator']
    concept = obj({
        'worksheetItemId': TEXT, 'candidateRef': TEXT,
        'baselineDefinitionRevision': TEXT, 'baselineDefinitionText': TEXT,
        'baselineIncludedScope': strings, 'baselineExcludedScope': strings,
        'baselineAliasCandidates': strings,
        'baselineDuplicateReviewCandidates': cprops['duplicateReviewCandidates'],
        'reviewQuestion': TEXT,
        'editorialOpinionRef': obj({'reviewRoundId': TEXT, 'candidateRef': TEXT}),
        'editorialRecommendationNotDecision': TEXT, 'boundaryProposalRefs': strings,
        'supplementReferences': strings, **pending,
        **{k: NULL for k in ('requestedDefinitionText', 'requestedScopeChanges', 'acceptedAliasDecisions',
                            'reviewedCanonicalConceptId', 'reviewedCanonicalConceptRevision')},
        'baselineConceptState': const('PROPOSED'),
    })
    mapping = obj({
        'worksheetItemId': TEXT, 'mappingCandidateRef': TEXT, 'candidateRef': TEXT,
        'sourceId': TEXT, 'sourceLocatorFromBaseline': locator,
        'effectiveStartInclusive': TEXT, 'effectiveEndInclusive': TEXT,
        'sourceSha256FromBaseline': TEXT, 'baselineScopeQuestion': TEXT, **pending,
        **{k: NULL for k in (
            'reviewedCanonicalConceptId', 'reviewedCanonicalConceptRevision', 'reviewedOfficialExamItemId',
            'sourceOnlyScope', 'conceptOnlyScope', 'overlappingScope', 'contradictoryEvidence',
            'proposedMatchKind', 'sourceEvidenceSummary', 'sourcePinpointRecheckedAt', 'sourcePinpointReviewer',
        )}, 'baselineMappingStage': const('PROPOSED'), 'baselineMatchKind': const('UNRESOLVED'), **HOLD,
    })
    relation = obj({
        'worksheetItemId': TEXT, 'relationCandidateRef': TEXT,
        'sourceCandidateRef': TEXT, 'targetCandidateRef': TEXT,
        'proposedRelationTypeFromBaseline': TEXT, 'baselineRationale': TEXT, 'reviewQuestion': TEXT,
        **pending, **{k: NULL for k in (
            'sourceCanonicalConceptId', 'targetCanonicalConceptId', 'requestedRelationType',
            'validStartInclusive', 'validEndExclusive', 'directionChecked', 'cycleCheckEvidence',
            'symmetricPersistencePolicy',
        )}, 'baselineRelationState': const('PROPOSED'),
    })
    boundary = obj({
        'worksheetItemId': TEXT, 'boundaryProposalRef': TEXT, 'candidateRef': TEXT,
        'proposalKind': TEXT, 'optionRefs': strings, 'affectedMappingRefs': strings,
        'affectedRelationRefs': strings, 'unresolvedScopesFromBaseline': strings,
        **pending, **{k: NULL for k in (
            'selectedOptionRefs', 'proposedNewDefinitionRevisions', 'existingCandidateDisposition',
        )}, 'adopted': const(False),
    })
    rights = obj({
        'worksheetItemId': TEXT, 'rightsSubjectRef': TEXT, 'sourceUrl': TEXT, 'sourcePinpoint': TEXT,
        'workVersionFromBaseline': {'type': ['string', 'object', 'null']}, 'metadataOrigin': TEXT,
        **{k: NULL for k in (
            'creator', 'verifiedRightsHolder', 'acquisitionDate', 'licenseOrPermissionBasis', 'intendedUse',
            'territory', 'attributionText', 'restrictions', 'expiresOn', 'nextReviewDate', 'evidenceDocument',
        )}, 'allowedActions': obj({k: NULL for k in ('store', 'transform', 'display', 'redistribute', 'commercialUse')}),
        **pending, 'currentRightsStatus': const('UNKNOWN'), **HOLD,
    })
    return obj({
        'format': const('REVIEW_ONLY_HUMAN_DECISION_WORKSHEET'), 'formatRevision': const(1),
        'createdOn': const(contract['createdOn']), 'timeZone': const('Asia/Seoul'),
        'preparedBy': const('AI_ASSISTED_EDITORIAL_PREPARATION'),
        'baseline': obj({k: const(v) for k, v in contract['baseline'].items()}),
        'instructions': array(TEXT, 1),
        'decisionVocabulary': obj({k: {'type': 'array', 'const': v} for k, v in contract['decisionVocabulary'].items()}),
        'decisionVocabularyIsLifecycle': const(False),
        'priorityGroups': array(obj({'priorityGroupId': TEXT, 'candidateRefs': strings,
                                    'mappingCandidateRefs': strings, 'reason': TEXT}), 6),
        'conceptReviewItems': array(concept, 16), 'mappingReviewItems': array(mapping, 38),
        'relationReviewItems': array(relation, 5), 'boundaryReviewItems': array(boundary, 3),
        'rightsReviewItems': array(rights, 20),
        'publicationBoundary': obj({
            'currentPublicationDecision': const('HOLD'), 'publicReleaseRequested': const(False),
            'rightsDecisionDoesNotAuthorizePublication': const(True), 'mergeRequested': const(False),
            'productionChangeRequested': const(False),
        }), 'completionSnapshot': obj({
            'meaningReviewItems': const(62), 'rightsReviewItems': const(20),
            **{k: const(0) for k in ('completedHumanReviews', 'approvedCanonicalMappings',
                                   'adoptedBoundaryProposals', 'authorizedReuseSubjects')},
        }), 'canonicalWrites': const(0), 'mappingPromotions': const(0),
    })


def validate_worksheet(data: Any, core_path: Path = DEFAULT_INPUT,
                       supplement_path: Path = DEFAULT_SUPPLEMENT) -> list[str]:
    contract = load_json(CONTRACT_PATH)['emptyWorksheet']
    errors = schema_errors(data, worksheet_schema(contract))
    if errors:
        return sorted(set(errors))
    core_raw, supplement_raw = core_path.read_bytes(), supplement_path.read_bytes()
    core, supplement = parse_json(core_raw.decode('utf-8')), parse_json(supplement_raw.decode('utf-8'))
    source_errors = validate_review(core) + validate_supplement(supplement, core_path)
    if source_errors:
        return ['WORKSHEET_SOURCE_INVALID'] + source_errors
    for raw, key in ((core_raw, 'coreBundleBlobSha'), (supplement_raw, 'supplementBlobSha')):
        sha = hashlib.sha1(b'blob ' + str(len(raw)).encode('ascii') + b'\0' + raw).hexdigest()
        if sha != contract['baseline'][key]:
            errors.append(f'{key}:WORKSHEET_SOURCE_BYTES_CHANGED')

    def expect(path: str, observed: Any, expected: Any) -> None:
        if _digest(observed) != _digest(expected):
            errors.append(path + ':WORKSHEET_BASELINE_MISMATCH')

    def rows(field: str, key: str, expected: dict | list, prefix: str) -> dict:
        values = data[field]
        ids = [r[key] for r in values]
        errors.extend(field + ':' + e for e in identifier_errors(ids, prefix, 'WORKSHEET_ITEM'))
        if len(ids) != len(expected) or set(ids) != set(expected):
            errors.append(field + ':WORKSHEET_ITEM_SET_CHANGED')
        item_ids = [r['worksheetItemId'] for r in values]
        errors.extend(field + ':' + e for e in identifier_errors(item_ids, '', 'WORKSHEET_ITEM'))
        return {r[key]: r for r in values}

    concepts = {r['candidateId']: r for r in core['conceptCandidates']}
    mappings = {r['mappingCandidateId']: r for r in core['mappingCandidates']}
    relations = {r['relationCandidateId']: r for r in core['conceptRelationCandidates']}
    sources = {r['sourceId']: r for r in core['officialSources']}
    tech = {r['basisId']: r for r in core['technicalDefinitionReferences']}
    round_ = core['editorialReviewRounds'][0]
    editorial = {r['candidateRef']: r for r in round_['records']}
    boundaries = {r['proposalId']: r for r in round_['boundaryProposals']}
    for cid, row in rows('conceptReviewItems', 'candidateRef', concepts, 'C').items():
        if cid not in concepts:
            continue
        c = concepts[cid]
        expected = {
            'worksheetItemId': 'CR-' + cid, 'baselineDefinitionRevision': c['definitionRevision'],
            'baselineDefinitionText': c['definitionKo'], 'baselineIncludedScope': c['includedScope'],
            'baselineExcludedScope': c['excludedScope'], 'baselineAliasCandidates': c['aliasCandidates'],
            'baselineDuplicateReviewCandidates': c['duplicateReviewCandidates'],
            'reviewQuestion': c['reviewQuestion'],
            'editorialOpinionRef': {'reviewRoundId': round_['reviewRoundId'], 'candidateRef': cid},
            'editorialRecommendationNotDecision': editorial[cid]['editorialRecommendation'],
            'boundaryProposalRefs': editorial[cid]['boundaryProposalRefs'],
            'supplementReferences': ['B18'] if cid == 'C12' else [],
        }
        for k, value in expected.items():
            expect(cid + '.' + k, row[k], value)
    for mid, row in rows('mappingReviewItems', 'mappingCandidateRef', mappings, 'M').items():
        if mid not in mappings:
            continue
        m = mappings[mid]; source = sources[m['sourceId']]
        expected = {
            'worksheetItemId': 'MR-' + mid, 'candidateRef': m['candidateConceptRef'], 'sourceId': m['sourceId'],
            'sourceLocatorFromBaseline': m['sourceLocator'], 'baselineScopeQuestion': m['scopeComparisonNote'],
            'effectiveStartInclusive': source['effectiveStartInclusive'], 'effectiveEndInclusive': source['effectiveEndInclusive'],
            'sourceSha256FromBaseline': source['sha256'],
        }
        for k, value in expected.items():
            expect(mid + '.' + k, row[k], value)
    for rid, row in rows('relationReviewItems', 'relationCandidateRef', relations, 'R').items():
        if rid not in relations:
            continue
        r = relations[rid]
        for k, value in {'worksheetItemId': 'ER-' + rid, 'sourceCandidateRef': r['sourceCandidateRef'],
                         'targetCandidateRef': r['targetCandidateRef'], 'proposedRelationTypeFromBaseline': r['proposedRelationType'],
                         'baselineRationale': r['rationale']}.items():
            expect(rid + '.' + k, row[k], value)
    for bid, row in rows('boundaryReviewItems', 'boundaryProposalRef', boundaries, 'BR').items():
        if bid not in boundaries:
            continue
        b = boundaries[bid]
        for k, value in {'worksheetItemId': 'BRW-' + bid, 'candidateRef': b['candidateRef'], 'proposalKind': b['kind'],
                         'optionRefs': [o['optionId'] for o in b['options']], 'affectedMappingRefs': b['mappingCandidateRefs'],
                         'affectedRelationRefs': b['relationCandidateRefs'], 'unresolvedScopesFromBaseline': b['uncoveredSourceScopes']}.items():
            expect(bid + '.' + k, row[k], value)
    for wid, row in rows('rightsReviewItems', 'worksheetItemId', contract['rightsSubjectBindings'], 'WR').items():
        subject = contract['rightsSubjectBindings'].get(wid)
        if subject is None:
            continue
        expect(wid + '.rightsSubjectRef', row['rightsSubjectRef'], subject)
        if subject in sources:
            s = sources[subject]
            metadata = [s['url'], contract['officialRightsPinpoint'], s['version'], 'CORE_OFFICIAL_SOURCE_METADATA']
        elif subject in tech:
            s = tech[subject]
            metadata = [s['url'], s['pinpoint'], s.get('publicationMetadata'), 'CORE_TECHNICAL_REFERENCE_METADATA']
        else:
            s = supplement['technicalReference']
            metadata = [s['resolvedUrl'], '; '.join(s['sectionsRead']),
                        {'distribution': s['distributionSeries'], 'package': s['packageName'], 'version': s['packageVersionDisplayed']},
                        'C12_SUPPLEMENT_METADATA']
        expect(wid + '.metadata', [row[k] for k in ('sourceUrl', 'sourcePinpoint', 'workVersionFromBaseline', 'metadataOrigin')], metadata)
    priority = data['priorityGroups']
    group_ids = [r['priorityGroupId'] for r in priority]
    errors.extend(identifier_errors(group_ids, 'P', 'PRIORITY_GROUP'))
    if set(group_ids) != set(contract['priorityGroups']) or len(group_ids) != len(contract['priorityGroups']):
        errors.append('WORKSHEET_PRIORITY_GROUPS_CHANGED')
    for field, expected_ids in (('candidateRefs', concepts), ('mappingCandidateRefs', mappings)):
        flattened = [value for group in priority for value in group[field]]
        if len(flattened) != len(expected_ids) or set(flattened) != set(expected_ids):
            errors.append(field + ':WORKSHEET_PRIORITY_PARTITION_CHANGED')
    for group in priority:
        expected = contract['priorityGroups'].get(group['priorityGroupId'], {})
        for field in ('candidateRefs', 'mappingCandidateRefs'):
            if set(group[field]) != set(expected.get(field, [])):
                errors.append(group['priorityGroupId'] + ':WORKSHEET_PRIORITY_BINDING_CHANGED')
    return sorted(set(errors))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path', nargs='?', type=Path, default=DEFAULT_WORKSHEET)
    parser.add_argument('--bundle', type=Path, default=DEFAULT_INPUT)
    parser.add_argument('--supplement', type=Path, default=DEFAULT_SUPPLEMENT)
    parser.add_argument('--mode', choices=('empty', 'delegated'), default='delegated',
                        help='Validate pending template or AI-delegated recommendations (default).')
    args = parser.parse_args(argv)
    try:
        if args.mode == 'delegated':
            try:
                from .qnet_delegated_validation import validate_delegated
            except ImportError:
                from qnet_delegated_validation import validate_delegated
            errors = validate_delegated(load_json(args.path), args.bundle, args.supplement)
        else:
            errors = validate_worksheet(load_json(args.path), args.bundle, args.supplement)
    except (OSError, ValueError, RecursionError) as exc:
        print(f'QNET_WORKSHEET_INVALID_INPUT: {exc}', file=sys.stderr)
        return 2
    if errors:
        print('\n'.join(errors), file=sys.stderr)
        return 1
    if args.mode == 'delegated':
        print('QNET_DELEGATED_WORKSHEET_VALID: meaning=62 rights=20; personalHumanAttestations=0; canonicalApprovals=0; publication=HOLD')
    else:
        print('QNET_EMPTY_WORKSHEET_VALID: meaning=62 rights=20 humanDecisions=0; publication=HOLD; officialMappingsCreated=0')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
