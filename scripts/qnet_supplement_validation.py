"""Read-only C12/B18 evidence checks against the exact preserved review bundle."""
from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path
from typing import Any

try:
    from .qnet_review_validation import (
        CONTRACT_PATH, DATE, DEFAULT_INPUT, EXPERT, HOLD, NULL, RIGHTS,
        ROOT, TEXT, URI, array, const, identifier_errors, load_json, parse_json,
        obj, reference_errors, review_schema, schema_errors, validate_review,
    )
except ImportError:
    from qnet_review_validation import (
        CONTRACT_PATH, DATE, DEFAULT_INPUT, EXPERT, HOLD, NULL, RIGHTS,
        ROOT, TEXT, URI, array, const, identifier_errors, load_json, parse_json,
        obj, reference_errors, review_schema, schema_errors, validate_review,
    )

DEFAULT_SUPPLEMENT = ROOT / 'ontology/QNET_INFO_PROCESS_ENGINEER_C12_EVIDENCE_20261020.json'


def supplement_schema() -> dict:
    # Same raw locator grammar as the core review format; no DTO conversion.
    locator = review_schema()['properties']['mappingCandidates']['items']['properties']['sourceLocator']
    technical = obj({
        'supplementLocalReferenceId': const('B18'), 'title': TEXT, 'requestedUrl': URI,
        'resolvedUrl': URI, 'sourceRole': const('UPSTREAM_MANPAGE_DISTRIBUTED_BY_UBUNTU'),
        'packageName': const('bash'), 'packageVersionDisplayed': TEXT,
        'distributionSeries': TEXT, 'inspectionStatus': const('BODY_EXCERPT_READ'),
        'sectionsRead': array(TEXT, 3), 'acquisitionMode': const('WEB_TEXT_RETRIEVAL'),
        'fileSha256': NULL, 'coverage': TEXT, 'limits': array(TEXT, 1), **RIGHTS,
    })
    comparison = obj({
        'candidateRef': const('C12'), 'definitionTextPreserved': TEXT,
        'finding': const('CORE_DESCRIPTION_SUPPORTED_BY_IMPLEMENTATION_MANPAGE'),
        'findingIsLifecycleState': const(False), 'definitionReviewState': const('PROPOSED'),
        'supportedClauses': array(obj({
            'claimId': TEXT, 'pinpoint': TEXT, 'observationKo': TEXT, 'coverage': TEXT,
        }), 3), 'unresolved': array(TEXT, 1), 'adoptedDefinitionChange': const(False), **EXPERT,
    })
    mapping = obj({
        'mappingCandidateRef': TEXT, 'sourceId': TEXT, 'sourceLocatorFromBaseline': locator,
        'useOfSupplement': TEXT, 'mappingStage': const('PROPOSED'),
        'matchKind': const('UNRESOLVED'), 'canonicalConceptId': NULL,
        'officialExamItemId': NULL, **EXPERT, **HOLD,
    })
    rights = obj({
        'copyrightNoticeObservation': obj({
            'section': TEXT, 'namedOrganization': TEXT, 'displayedYearRange': TEXT,
        }), 'verifiedRightsHolder': NULL, 'permissionEvidence': NULL,
        'licenseAssessment': const('NOT_PERFORMED'), 'intendedUse': TEXT,
        'allowedReuseActions': NULL, 'territory': NULL, 'expiresOn': NULL,
        'rightsReviewer': NULL, 'decision': NULL, **RIGHTS,
    })
    return obj({
        'format': const('REVIEW_ONLY_DEFINITION_EVIDENCE_SUPPLEMENT'),
        'formatRevision': const(1), 'checkedOn': DATE, 'timeZone': const('Asia/Seoul'),
        'authoringMethod': const('AI_ASSISTED_SOURCE_COMPARISON'),
        'baseline': obj({
            'repository': TEXT, 'commit': TEXT, 'bundlePath': TEXT, 'bundleBlobSha': TEXT,
            'candidateRef': const('C12'), 'definitionRevision': TEXT,
        }), 'technicalReference': technical, 'definitionComparison': comparison,
        'mappingComparisons': array(mapping, 2),
        'retrievalHistory': obj({
            'earlierB10Status': const('SEARCH_SNIPPET_ONLY_BODY_UNVERIFIED'),
            'earlierB10StatusPreserved': const(True),
            'currentRetries': array(obj({'url': URI, 'result': TEXT}), 3),
        }), 'rightsReview': rights, 'changeBoundary': obj({
            **{key: const(0) for key in (
                'canonicalWrites', 'officialMappingsCreated', 'mappingPromotions', 'newOfficialQnetSources',
            )}, 'originalBundleUnchanged': const(True),
            'originalConceptCount': const(16), 'originalMappingCount': const(38),
            'originalRelationCount': const(5), 'originalTechnicalReferenceCount': const(17),
        }), **HOLD,
    })


def validate_supplement(data: Any, bundle_path: Path = DEFAULT_INPUT) -> list[str]:
    """Read only; the supplement cannot select another path or self-attest byte identity."""
    errors = schema_errors(data, supplement_schema())
    if errors:
        return sorted(set(errors))
    raw = bundle_path.read_bytes()
    bundle = parse_json(raw.decode('utf-8'))
    bundle_errors = validate_review(bundle)
    if bundle_errors:
        return ['SUPPLEMENT_BASE_BUNDLE_INVALID'] + bundle_errors
    blob_sha = hashlib.sha1(b'blob ' + str(len(raw)).encode('ascii') + b'\0' + raw).hexdigest()
    contract = load_json(CONTRACT_PATH)['definitionSupplement']
    if data['baseline'] != contract['baseline']:
        errors.append('SUPPLEMENT_BASELINE_CHANGED')
    if blob_sha != contract['baseline']['bundleBlobSha']:
        errors.append('SUPPLEMENT_ORIGINAL_BUNDLE_BYTES_CHANGED')
    if data['checkedOn'] != contract['checkedOn']:
        errors.append('SUPPLEMENT_OBSERVATION_DATE_CHANGED')
    reference = data['technicalReference']
    if {key: reference[key] for key in contract['technicalReferenceIdentity']} != contract['technicalReferenceIdentity']:
        errors.append('SUPPLEMENT_TECHNICAL_REFERENCE_CHANGED')
    c12 = next(c for c in bundle['conceptCandidates'] if c['candidateId'] == 'C12')
    if (data['definitionComparison']['definitionTextPreserved'] != c12['definitionKo']
            or data['baseline']['definitionRevision'] != c12['definitionRevision']):
        errors.append('SUPPLEMENT_DEFINITION_BASELINE_MISMATCH')
    b10 = next(b for b in bundle['technicalDefinitionReferences'] if b['basisId'] == 'B10')
    if data['retrievalHistory']['earlierB10Status'] != b10['inspectionStatus']:
        errors.append('SUPPLEMENT_B10_STATUS_MISMATCH')
    if data['retrievalHistory'] != contract['retrievalHistory']:
        errors.append('SUPPLEMENT_RETRIEVAL_HISTORY_CHANGED')
    if data['rightsReview']['copyrightNoticeObservation'] != contract['copyrightNoticeObservation']:
        errors.append('SUPPLEMENT_COPYRIGHT_OBSERVATION_CHANGED')
    clauses = data['definitionComparison']['supportedClauses']
    ids = [clause['claimId'] for clause in clauses]
    errors.extend(identifier_errors(ids, 'SC', 'CLAIM'))
    if set(ids) != set(contract['clausePinpoints']) or len(ids) != len(contract['clausePinpoints']):
        errors.append('SUPPLEMENT_CLAIM_IDS_CHANGED')
    for clause in clauses:
        if clause['pinpoint'] != contract['clausePinpoints'].get(clause['claimId']):
            errors.append(clause['claimId'] + ':SUPPLEMENT_CLAIM_PINPOINT_CHANGED')
        errors.extend(reference_errors([clause['pinpoint']], set(reference['sectionsRead']), 'INSPECTED_SECTION'))
    mappings = {m['mappingCandidateId']: m for m in bundle['mappingCandidates']}
    ids = [m['mappingCandidateRef'] for m in data['mappingComparisons']]
    errors.extend(identifier_errors(ids, 'M', 'SUPPLEMENT_MAPPING'))
    if set(ids) != {'M12', 'M22'} or len(ids) != 2:
        errors.append('SUPPLEMENT_MAPPING_IDS_CHANGED')
    for row in data['mappingComparisons']:
        mid = row['mappingCandidateRef']
        errors.extend(reference_errors([mid], set(mappings), 'MAPPING'))
        original = mappings.get(mid)
        if original and (original['candidateConceptRef'] != 'C12'
                         or row['sourceId'] != original['sourceId']
                         or row['sourceLocatorFromBaseline'] != original['sourceLocator']):
            errors.append(mid + ':SUPPLEMENT_MAPPING_BASELINE_MISMATCH')
    return sorted(set(errors))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path', nargs='?', type=Path, default=DEFAULT_SUPPLEMENT)
    parser.add_argument('--bundle', type=Path, default=DEFAULT_INPUT)
    args = parser.parse_args(argv)
    try:
        errors = validate_supplement(load_json(args.path), args.bundle)
    except (OSError, ValueError, RecursionError) as exc:
        print(f'QNET_SUPPLEMENT_INVALID_INPUT: {exc}', file=sys.stderr)
        return 2
    if errors:
        print('\n'.join(errors), file=sys.stderr)
        return 1
    print('QNET_SUPPLEMENT_VALID: B18 C12 SC01-SC03 M12/M22; originalBundleUnchanged=true; publication=HOLD; officialMappingsCreated=0')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
