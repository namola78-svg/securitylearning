"""Offline, read-only invariants for the pinned Q-net editorial review bundle.

This is not a DTO importer, evidence verifier, approval engine, or publisher.
The independent contract records identity/provenance, never draft definitions.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import date, timedelta
from pathlib import Path
from typing import Any

try:  # Support both direct CLI execution and package imports.
    from .integration_contract_validation import schema_errors
    from .ontology_validation import (
        find_credential_version_overlaps, has_cycle, identifier_errors,
        is_active, reference_errors, relation_direction_errors,
    )
except ImportError:
    from integration_contract_validation import schema_errors
    from ontology_validation import (
        find_credential_version_overlaps, has_cycle, identifier_errors,
        is_active, reference_errors, relation_direction_errors,
    )

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / 'ontology/QNET_INFO_PROCESS_ENGINEER_CONCEPT_DRAFTS_20261020.json'
CONTRACT_PATH = ROOT / 'ontology/qnet-review-invariants-v1.json'

# All objects are closed. Additional approval/import/rights fields fail closed.
TEXT = {'type': 'string', 'minLength': 1}
INTEGER = {'type': 'integer', 'minimum': 1}
NULL = {'type': 'null'}
DATE = {'type': 'string', 'pattern': r'\d{4}-\d{2}-\d{2}', 'format': 'date'}
URI = {'type': 'string', 'format': 'uri'}
SHA = {'type': 'string', 'pattern': '[a-f0-9]{40}'}


def const(value: Any) -> dict:
    kind = {str: 'string', int: 'integer', bool: 'boolean', type(None): 'null'}[type(value)]
    return {'type': kind, 'const': value}


def git_blob_sha(raw: bytes) -> str:
    """Identify actual baseline bytes, never a digest claimed inside the input."""
    return hashlib.sha1(b'blob ' + str(len(raw)).encode('ascii') + b'\0' + raw).hexdigest()


def pinned_schema(value: Any) -> dict:
    """Closed metadata shape; callers also compare nested arrays using _digest."""
    if isinstance(value, dict):
        return obj({key: pinned_schema(item) for key, item in value.items()})
    if isinstance(value, list):
        return {'type': 'array'}
    return const(value)


def array(items: dict, minimum: int = 0, unique: bool = True) -> dict:
    return {'type': 'array', 'items': items, 'minItems': minimum, 'uniqueItems': unique}


def obj(required: dict, optional: dict | None = None) -> dict:
    return {'type': 'object', 'required': list(required),
            'properties': {**required, **(optional or {})}, 'additionalProperties': False}


HOLD = {'publicationDecision': const('HOLD')}
RIGHTS = {'rightsStatus': const('UNKNOWN'), **HOLD}
EXPERT = {'expertReviewer': NULL, 'expertDecision': NULL}
HUMAN = {'humanExpertReviewer': NULL, 'humanExpertDecision': NULL}
STRINGS = array(TEXT)


def review_schema() -> dict:
    source = obj({
        'sourceId': TEXT, 'version': TEXT, 'reportId': INTEGER, 'pages': INTEGER,
        'file': TEXT, 'sha256': {'type': 'string', 'pattern': '[a-f0-9]{64}'},
        'effectiveStartInclusive': DATE, 'effectiveEndInclusive': DATE,
        'canonicalEndExclusiveProposal': DATE, 'url': URI,
        'documentVerificationState': const('SOURCE_DOCUMENT_VERIFIED'), **RIGHTS,
    })
    metadata = obj({
        'author': TEXT, 'venue': TEXT, 'volume': INTEGER, 'issue': INTEGER,
        'date': TEXT, 'doi': TEXT, 'hostRole': TEXT, 'pdfPhysicalPages': INTEGER,
    }, {'pages': TEXT, 'fullPaperPages': TEXT, 'availableExcerptPages': TEXT, 'discoveryUrl': URI})
    basis = obj({
        'basisId': TEXT, 'title': TEXT, 'url': URI, 'pinpoint': TEXT,
        'inspectionStatus': TEXT, 'scopeLimit': TEXT, 'checkedOn': DATE, **RIGHTS,
    }, {'additionalInspectedPinpoints': STRINGS, 'publicationMetadata': metadata})
    concept = obj({
        'candidateId': TEXT, 'canonicalConceptId': NULL, 'proposedLabelKo': TEXT,
        'proposedLabelEn': TEXT, 'definitionKo': TEXT, 'includedScope': array(TEXT, 1),
        'excludedScope': array(TEXT, 1), 'aliasCandidates': STRINGS, 'definitionBasisIds': STRINGS,
        'definitionBasisKind': const('EDITORIAL_SYNTHESIS_NOT_OFFICIAL_DEFINITION'),
        'duplicateReviewCandidates': array(obj({
            'existingId': TEXT, 'decision': const('UNRESOLVED'), 'reason': TEXT,
        })), 'reviewQuestion': TEXT, 'definitionRevision': TEXT,
        'definitionReviewState': const('PROPOSED'), **EXPERT, **RIGHTS,
    })
    locator = obj({
        'examMode': {'type': 'string', 'enum': ['WRITTEN', 'PRACTICAL']},
        'subjectRaw': TEXT, 'majorRaw': TEXT, 'detailRaw': TEXT,
        'detailPrintedOrdinalRaw': {'type': ['string', 'null']},
        'detailSiblingPosition': INTEGER, 'leafRaw': {'type': ['string', 'null']},
        'pdfPhysicalPages': array(INTEGER, 1),
        'locatorScope': {'type': 'string', 'enum': ['DETAIL', 'LEAF', 'PERFORMANCE_CRITERION']},
    }, {'performanceOrdinal': {'type': ['integer', 'null'], 'minimum': 1},
        'extractedLeafTableRows': array(obj({'page': INTEGER, 'row': INTEGER}), 1)})
    mapping = obj({
        'mappingCandidateId': TEXT, 'candidateConceptRef': TEXT, 'canonicalConceptId': NULL,
        'officialExamItemId': NULL, 'sourceId': TEXT, 'sourceLocator': locator,
        'mappingStage': const('PROPOSED'), 'matchKind': const('UNRESOLVED'),
        'sourcePinpointObservation': const('LOCATED_IN_CAPTURED_DOCUMENT'),
        'scopeComparisonNote': TEXT, **EXPERT, **HOLD,
    })
    relation = obj({
        'relationCandidateId': TEXT, 'sourceCandidateRef': TEXT, 'targetCandidateRef': TEXT,
        'proposedRelationType': {'type': 'string', 'enum': ['broader', 'related']},
        'state': const('PROPOSED'), **EXPERT, 'rationale': TEXT,
    })
    option = obj({
        'optionId': TEXT, 'labelKo': TEXT, 'labelEn': TEXT, 'definitionKo': TEXT,
        'includedScope': array(TEXT, 1), 'excludedScope': array(TEXT, 1), 'basisIds': STRINGS,
        'evidenceLimits': TEXT, 'canonicalConceptId': NULL, 'state': const('PROPOSED'),
        **HUMAN, **HOLD,
    })
    boundary = obj({
        'proposalId': TEXT, 'kind': {'type': 'string', 'enum': ['SPLIT_PROPOSAL', 'SCOPE_ALTERNATIVES']},
        'candidateRef': TEXT, 'decision': const('UNDECIDED'), 'mappingCandidateRefs': STRINGS,
        'relationCandidateRefs': STRINGS, 'rationale': TEXT, 'options': array(option, 2),
        'uncoveredSourceScopes': array(TEXT, 1), 'adopted': const(False),
    }, {'contextOnlySourceLocators': array(obj({
        'sourceId': TEXT, 'examMode': const('PRACTICAL'), 'major': TEXT, 'detail': TEXT,
        'pdfPhysicalPages': array(INTEGER, 1),
    }), 1)})
    record = obj({
        'candidateRef': TEXT, 'editorialRecommendation': TEXT, 'reason': TEXT,
        'recommendedNextStep': TEXT, 'additionalBasisIds': STRINGS,
        'mappingCandidateRefs': STRINGS, 'boundaryProposalRefs': STRINGS,
        'reviewState': const('PROPOSED'), 'reviewMethod': const('AI_EDITORIAL_ANALYSIS'),
        **HUMAN, **HOLD,
    }, {'proposedReplacementDefinition': obj({
        'revision': TEXT, 'textKo': TEXT, 'adopted': const(False),
    })})
    round_spec = obj({
        'reviewRoundId': TEXT, 'baselineCommit': SHA, 'checkedOn': DATE,
        'reviewMethod': const('AI_EDITORIAL_ANALYSIS_NOT_HUMAN_EXPERT_APPROVAL'),
        'records': array(record, 16), 'boundaryProposals': array(boundary, 3),
        'failedRetrievalAttempts': array(obj({
            'url': URI, 'result': {'type': 'string', 'enum': ['FETCH_FAILED_NO_BODY', 'HTTP_503_NO_BODY']},
        }), 1), 'canonicalWrites': const(0), 'mappingPromotions': const(0), **HUMAN, **RIGHTS,
    })
    return obj({
        'format': const('REVIEW_ONLY_CONCEPT_PROPOSALS'), 'formatRevision': const(1),
        'createdOn': DATE, 'timeZone': const('Asia/Seoul'), 'snapshotCommit': SHA,
        'authoringMethod': const('AI_ASSISTED_EDITORIAL_DRAFT'), 'canonicalWrites': const(0),
        'officialMappingsCreated': const(0), **RIGHTS, 'notes': array(TEXT, 1),
        'officialSources': array(source, 2), 'technicalDefinitionReferences': array(basis, 17),
        'conceptCandidates': array(concept, 16), 'mappingCandidates': array(mapping, 38),
        'conceptRelationCandidates': array(relation, 5), 'editorialReviewRounds': array(round_spec, 1),
    })


def _unique_object(pairs: list[tuple[str, Any]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('DUPLICATE_JSON_KEY: ' + key)
        result[key] = value
    return result


def _invalid_constant(value: str) -> None:
    raise ValueError('NON_FINITE_JSON_NUMBER: ' + value)


def parse_json(text: str) -> Any:
    return json.loads(text, object_pairs_hook=_unique_object,
                      parse_constant=_invalid_constant)


def load_json(path: Path) -> Any:
    return parse_json(path.read_text(encoding='utf-8'))


def _digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                    separators=(',', ':')).encode('utf-8')).hexdigest()


def validate_review(data: Any) -> list[str]:
    """Return stable path-qualified errors; never mutate data or grant approval."""
    errors = schema_errors(data, review_schema())
    if errors:  # Semantic checks only operate on well-typed, complete records.
        return sorted(set(errors))
    contract = load_json(CONTRACT_PATH)
    if {key: data[key] for key in contract['bundleProvenance']} != contract['bundleProvenance']:
        errors.append('BUNDLE_PROVENANCE_CHANGED')

    def report(path: str, values: list[str]) -> None:
        errors.extend(f'{path}:{value}' for value in values)

    def index(rows: list[dict], key: str, expected: list[str], prefix: str, kind: str) -> dict:
        ids = [row[key] for row in rows]
        report(key, identifier_errors(ids, prefix, kind))
        if set(ids) != set(expected) or len(ids) != len(expected):
            errors.append(f'{key}:IDENTIFIER_SET_CHANGED')
        return {row[key]: row for row in rows}

    concepts = index(data['conceptCandidates'], 'candidateId', contract['conceptIds'], 'C', 'CONCEPT')
    mappings = index(data['mappingCandidates'], 'mappingCandidateId', list(contract['mappingBindings']), 'M', 'MAPPING')
    relations = index(data['conceptRelationCandidates'], 'relationCandidateId', list(contract['relations']), 'R', 'RELATION')
    sources = index(data['officialSources'], 'sourceId', list(contract['officialSources']), 'qnet-', 'SOURCE')
    bases = index(data['technicalDefinitionReferences'], 'basisId', list(contract['technicalReferences']), 'B', 'BASIS')

    def refs(path: str, values: list[str], known: dict | list, kind: str) -> None:
        report(path, reference_errors(values, set(known), kind))

    periods = []
    for sid, source in sources.items():
        if source != contract['officialSources'].get(sid):
            errors.append(f'{sid}:SOURCE_IDENTITY_OR_PERIOD_CHANGED')
        start = date.fromisoformat(source['effectiveStartInclusive'])
        end = date.fromisoformat(source['effectiveEndInclusive'])
        exclusive = date.fromisoformat(source['canonicalEndExclusiveProposal'])
        if start > end or end == date.max or exclusive != end + timedelta(days=1):
            errors.append(f'{sid}:INVALID_SOURCE_INTERVAL')
        period = {'id': sid, 'credentialId': 'cred:info_process_engineer',
                  'validFrom': start.isoformat(), 'validTo': exclusive.isoformat()}
        periods.append(period)
        # Reuse half-open interval semantics; not a claim of current/future approval.
        if not is_active(period, start) or not is_active(period, end) or is_active(period, exclusive):
            errors.append(f'{sid}:SOURCE_INTERVAL_BOUNDARY_ERROR')
    if find_credential_version_overlaps(periods):
        errors.append('SOURCE_INTERVAL_OVERLAP')

    for bid, basis in bases.items():
        expected = contract['technicalReferences'].get(bid)
        observed = {k: basis.get(k) for k in (
            'url', 'inspectionStatus', 'publicationMetadata', 'pinpoint',
            'additionalInspectedPinpoints', 'checkedOn',
        )}
        if observed != expected:
            errors.append(f'{bid}:TECHNICAL_REFERENCE_PROVENANCE_CHANGED')

    for cid, concept in concepts.items():
        if [concept['proposedLabelKo'], concept['proposedLabelEn']] != contract['conceptLabels'].get(cid):
            errors.append(f'{cid}:CONCEPT_IDENTITY_CHANGED')
        refs(cid, concept['definitionBasisIds'], bases, 'BASIS')
        refs(cid, [r['existingId'] for r in concept['duplicateReviewCandidates']], contract['existingConceptIds'], 'EXISTING_CONCEPT')

    def locator_errors(path: str, sid: str, locator: dict) -> None:
        refs(path, [sid], sources, 'OFFICIAL_SOURCE')
        if sid not in sources:
            return
        pages = locator['pdfPhysicalPages']
        if any(page > sources[sid]['pages'] for page in pages):
            errors.append(f'{path}:SOURCE_PAGE_OUT_OF_RANGE')
        if any(row['page'] not in pages for row in locator.get('extractedLeafTableRows', [])):
            errors.append(f'{path}:EXTRACTED_ROW_OUTSIDE_LOCATOR_PAGES')

    for mid, mapping in mappings.items():
        refs(mid, [mapping['candidateConceptRef']], concepts, 'CONCEPT')
        locator_errors(mid, mapping['sourceId'], mapping['sourceLocator'])
        binding = [mapping['candidateConceptRef'], mapping['sourceId'], _digest(mapping['sourceLocator'])]
        if binding != contract['mappingBindings'].get(mid):
            errors.append(f'{mid}:MAPPING_IDENTITY_CHANGED')
    modes = [m['sourceLocator']['examMode'] for m in mappings.values()]
    if modes.count('WRITTEN') != 26 or modes.count('PRACTICAL') != 12:
        errors.append('MAPPING_EXAM_MODE_COUNTS_CHANGED')

    hierarchy = []
    for rid, relation in relations.items():
        refs(rid, [relation['sourceCandidateRef'], relation['targetCandidateRef']], concepts, 'CONCEPT')
        expected = contract['relations'].get(rid)
        if expected:
            report(rid, relation_direction_errors(
                {'subject': relation['sourceCandidateRef'], 'object': relation['targetCandidateRef']},
                expected[0], expected[1]))
            if relation['proposedRelationType'] != expected[2]:
                errors.append(f'{rid}:RELATION_TYPE_CHANGED')
        if relation['proposedRelationType'] == 'broader':
            hierarchy.append((relation['sourceCandidateRef'], relation['targetCandidateRef']))
    if has_cycle(hierarchy):
        errors.append('PROPOSED_HIERARCHY_CYCLE')

    rounds = index(data['editorialReviewRounds'], 'reviewRoundId', list(contract['editorialRounds']), 'editorial-', 'REVIEW_ROUND')
    for round_id, review in rounds.items():
        expected = contract['editorialRounds'].get(round_id, {})
        if any(review[key] != expected.get(key) for key in ('baselineCommit', 'checkedOn')):
            errors.append(f'{round_id}:EDITORIAL_PROVENANCE_CHANGED')
        records = index(review['records'], 'candidateRef', contract['conceptIds'], 'C', 'EDITORIAL_CONCEPT')
        boundaries = index(review['boundaryProposals'], 'proposalId', list(expected.get('boundaryBindings', {})), 'BR', 'BOUNDARY')
        if {cid for cid, record in records.items() if 'proposedReplacementDefinition' in record} != set(expected.get('replacementDefinitionCandidates', [])):
            errors.append(f'{round_id}:REPLACEMENT_DEFINITION_RECORDS_CHANGED')
        for cid, record in records.items():
            refs(cid, [cid], concepts, 'CONCEPT')
            refs(cid, record['additionalBasisIds'], bases, 'BASIS')
            refs(cid, record['mappingCandidateRefs'], mappings, 'MAPPING')
            refs(cid, record['boundaryProposalRefs'], boundaries, 'BOUNDARY')
            if set(record['mappingCandidateRefs']) != {mid for mid, m in mappings.items() if m['candidateConceptRef'] == cid}:
                errors.append(f'{cid}:EDITORIAL_MAPPING_SCOPE_MISMATCH')
            if set(record['boundaryProposalRefs']) != {bid for bid, b in boundaries.items() if b['candidateRef'] == cid}:
                errors.append(f'{cid}:EDITORIAL_BOUNDARY_SCOPE_MISMATCH')
        for bid, boundary in boundaries.items():
            refs(bid, [boundary['candidateRef']], concepts, 'CONCEPT')
            refs(bid, boundary['mappingCandidateRefs'], mappings, 'MAPPING')
            refs(bid, boundary['relationCandidateRefs'], relations, 'RELATION')
            for mid in boundary['mappingCandidateRefs']:
                if mid in mappings and mappings[mid]['candidateConceptRef'] != boundary['candidateRef']:
                    errors.append(f'{bid}:BOUNDARY_MAPPING_SCOPE_MISMATCH')
            for rid in boundary['relationCandidateRefs']:
                if rid in relations and boundary['candidateRef'] not in (relations[rid]['sourceCandidateRef'], relations[rid]['targetCandidateRef']):
                    errors.append(f'{bid}:BOUNDARY_RELATION_SCOPE_MISMATCH')
            pinned = expected.get('boundaryBindings', {}).get(bid, {})
            if boundary['candidateRef'] != pinned.get('candidateRef'):
                errors.append(f'{bid}:BOUNDARY_IDENTITY_CHANGED')
            if boundary['kind'] != pinned.get('kind'):
                errors.append(f'{bid}:BOUNDARY_KIND_CHANGED')
            if any(set(boundary[key]) != set(pinned.get(key, [])) for key in ('mappingCandidateRefs', 'relationCandidateRefs')):
                errors.append(f'{bid}:BOUNDARY_EVIDENCE_LINKS_CHANGED')
            if boundary.get('contextOnlySourceLocators') != pinned.get('contextOnlySourceLocators'):
                errors.append(f'{bid}:CONTEXT_SOURCE_EVIDENCE_CHANGED')
            options = index(boundary['options'], 'optionId', pinned.get('optionIds', []), bid + '-', 'OPTION')
            for oid, option in options.items():
                if [option['labelKo'], option['labelEn']] != pinned.get('optionLabels', {}).get(oid):
                    errors.append(f'{oid}:OPTION_IDENTITY_CHANGED')
                refs(oid, option['basisIds'], bases, 'BASIS')
            for locator in boundary.get('contextOnlySourceLocators', []):
                locator_errors(bid, locator['sourceId'], locator)
        if review['failedRetrievalAttempts'] != expected.get('failedRetrievalAttempts'):
            errors.append(f'{round_id}:FAILED_RETRIEVAL_PROVENANCE_CHANGED')
    return sorted(set(errors))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path', nargs='?', type=Path, default=DEFAULT_INPUT)
    args = parser.parse_args(argv)
    try:
        errors = validate_review(load_json(args.path))
    except (OSError, ValueError, RecursionError) as exc:
        print(f'QNET_REVIEW_INVALID_INPUT: {exc}', file=sys.stderr)
        return 2
    if errors:
        print('\n'.join(errors), file=sys.stderr)
        return 1
    print('QNET_REVIEW_VALID: concepts=16 mappings=38 relations=5; publication=HOLD; canonicalWrites=0; officialMappingsCreated=0')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
