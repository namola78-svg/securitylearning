"""Read-only C11 evidence and selected-paper inspection integrity checks."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

try:
    from .qnet_review_validation import (
        ROOT, CONTRACT_PATH, DEFAULT_INPUT, TEXT, array, obj, pinned_schema,
        load_json, parse_json, schema_errors, git_blob_sha, _digest,
        identifier_errors, reference_errors,
    )
    from .qnet_revision_validation import DEFAULT_REVISION
    from .qnet_recomparison_validation import validate_recomparison
except ImportError:
    from qnet_review_validation import (
        ROOT, CONTRACT_PATH, DEFAULT_INPUT, TEXT, array, obj, pinned_schema,
        load_json, parse_json, schema_errors, git_blob_sha, _digest,
        identifier_errors, reference_errors,
    )
    from qnet_revision_validation import DEFAULT_REVISION
    from qnet_recomparison_validation import validate_recomparison

DEFAULT_C11 = ROOT / 'ontology/QNET_INFO_PROCESS_ENGINEER_C11_EVIDENCE_20261020.json'
FOLLOWUP_KEYS = ('paperBodyFollowups', 'currentPaperReadingSummary')
HISTORY_OBJECTS = (
    'reviewAssignment', 'baseline', 'definitionSnapshot', 'boundarySnapshot', 'relationSnapshot',
    'terminologyComparison', 'sourceConflictReview', 'officialSourceContext', 'editorialConclusion',
    'derivedEditorialContentRights', 'changeBoundary', 'validation',
)


def c11_schema(contract: dict) -> dict:
    # The initial supplement is immutable history. Its complete type-sensitive
    # fingerprint is checked before any nested historical object is used.
    historical = {key: {'type': 'object'} for key in HISTORY_OBJECTS}
    historical.update({key: array({'type': 'object'}, minimum) for key, minimum in (
        ('technicalReferences', 4), ('claimComparisons', 4), ('mappingComparisons', 2), ('rightsReviews', 4),
    )})
    historical.update({key: TEXT for key in (
        'format', 'checkedOn', 'timeZone', 'authoringMethod', 'referenceNamespace', 'publicationDecision',
    )})
    historical['formatRevision'] = {'type': 'integer'}
    finding = obj({
        'findingId': TEXT, 'kind': TEXT, 'section': TEXT,
        'printedPage': {'type': 'integer', 'minimum': 1},
        'pdfPhysicalPage1Based': {'type': 'integer', 'minimum': 1},
        'summaryKo': TEXT, 'isOfficialExamScopeAssertion': {'type': 'boolean'},
    })
    followup = obj({**{key: pinned_schema(value) for key, value in contract['followupMetadata'].items()},
                    'formalFindings': array(finding, 3)})
    return obj({**historical, 'paperBodyFollowups': array(followup, 1),
                'currentPaperReadingSummary': pinned_schema(contract['currentPaperReadingSummary'])})


def validate_c11(data: Any, core_path: Path = DEFAULT_INPUT,
                 revision_path: Path = DEFAULT_REVISION, **baseline_paths) -> list[str]:
    contract = load_json(CONTRACT_PATH)['c11Supplement']
    errors = schema_errors(data, c11_schema(contract))
    if errors:
        return sorted(set(errors))

    def expect(label: str, actual: Any, expected: Any) -> None:
        if _digest(actual) != _digest(expected):
            errors.append(label + ':C11_BASELINE_MISMATCH')

    history = {key: value for key, value in data.items() if key not in FOLLOWUP_KEYS}
    expect('initialHistory', _digest(history), contract['initialHistoryDigest'])
    if len(data['paperBodyFollowups']) != 1:
        errors.append('C11_INSPECTION_ID_SET_CHANGED')
    followup = data['paperBodyFollowups'][0]
    expect('followupMetadata', {key: value for key, value in followup.items() if key != 'formalFindings'},
           contract['followupMetadata'])
    expect('currentPaperReadingSummary', data['currentPaperReadingSummary'], contract['currentPaperReadingSummary'])
    if errors:
        return sorted(set(errors))  # Never dereference unverified history or metadata.

    snapshots = {}
    for label, path, sha_key in (('core', core_path, 'originalBundleBlobSha'),
                                 ('revision', revision_path, 'revisedBundleBlobSha')):
        raw = path.read_bytes()
        if git_blob_sha(raw) != contract['baseline'][sha_key]:
            errors.append(label + ':C11_BASELINE_BYTES_CHANGED')
        snapshots[label] = parse_json(raw.decode('utf-8'))
    if errors:
        return sorted(set(errors))
    source_errors = validate_recomparison(snapshots['revision'], core_path=core_path, **baseline_paths)
    if source_errors:
        return ['C11_SOURCE_INVALID'] + source_errors
    core, revised = snapshots['core'], snapshots['revision']
    expect('baseline', data['baseline'], contract['baseline'])
    expect('definitionSnapshot', data['definitionSnapshot'],
           next(c for c in revised['conceptCandidates'] if c['candidateId'] == 'C11'))
    expect('relationSnapshot', data['relationSnapshot'],
           next(r for r in revised['conceptRelationCandidates'] if r['relationCandidateId'] == 'R04'))
    expect('boundarySnapshot', data['boundarySnapshot'],
           next(b for b in core['editorialReviewRounds'][0]['boundaryProposals'] if b['proposalId'] == 'BR02'))

    def index(rows: list[dict], key: str, expected: set[str], prefix: str) -> dict:
        ids = [row[key] for row in rows]
        errors.extend(identifier_errors(ids, prefix, 'C11_RECORD'))
        if len(ids) != len(expected) or set(ids) != expected:
            errors.append(key + ':C11_ID_SET_CHANGED')
        return {row[key]: row for row in rows}

    refs = index(data['technicalReferences'], 'referenceId', {f'C11-REF{i:02}' for i in range(1, 5)}, 'C11-REF')
    rights = index(data['rightsReviews'], 'rightsSubjectRef', set(refs), 'C11-REF')
    for rid, row in rights.items():
        expect(rid + '.rightsUrl', row['sourceUrl'], refs[rid]['url'])
        expect(rid + '.rightsVersion', row['workVersion'], refs[rid]['workVersion'])
    claims = index(data['claimComparisons'], 'claimId', {f'C11-S{i:02}' for i in range(1, 5)}, 'C11-S')
    for cid, row in claims.items():
        errors.extend(reference_errors(row['referenceIds'], set(refs), cid + '_TECHNICAL_REFERENCE'))
    mappings = {m['mappingCandidateId']: m for m in revised['mappingCandidates']}
    for mid, row in index(data['mappingComparisons'], 'mappingCandidateRef', {'M11', 'M21'}, 'M').items():
        original = mappings[mid]
        expect(mid + '.target', row['candidateRef'], original['candidateConceptRef'])
        for key, source_key in (('sourceLocatorFromBaseline', 'sourceLocator'), ('sourceId', 'sourceId'),
                                ('sourceSha256FromBaseline', 'sourceSha256FromBaseline'),
                                ('effectiveStartInclusive', 'effectiveStartInclusive'), ('effectiveEndInclusive', 'effectiveEndInclusive')):
            expect(mid + '.' + key, row[key], original[source_key])
    conflict = data['sourceConflictReview']
    errors.extend(reference_errors([conflict['claimReferenceId'], conflict['counterEvidenceReferenceId'],
                                   followup['existingReferenceId'], followup['fileUseScopeReview']['sameWorkRightsSubjectRef']],
                                  set(refs), 'C11_TECHNICAL_REFERENCE'))
    expect('priorAbstractStatus', followup['priorInspectionStatus'], refs[followup['existingReferenceId']]['inspectionStatus'])
    expect('conflictRef', followup['conflictHandling']['existingConflictRef'], conflict['conflictId'])
    expect('conflictDecision', followup['conflictHandling']['decisionPreserved'], conflict['editorialDecision'])
    expect('paperRightsUrl', followup['fileUseScopeReview']['resourceUrl'], followup['acquisition']['linkedPdfUrl'])

    acquisition, scope = followup['acquisition'], followup['readingScope']
    # Printed pages 262-278 correspond to physical pages 1-17. This verifies
    # recorded location consistency, not the PDF bytes or theorem correctness.
    print_start, print_end = map(int, acquisition['publication']['printedPages'].split('–'))
    expect('paperPageCount', acquisition['pdfPageCount'], print_end - print_start + 1)
    inspected = {p['pdfPhysicalPage1Based'] for p in scope['pinpoints']}
    for pinpoint in scope['pinpoints']:
        expect('paperPinpoint', pinpoint['printedPage'], print_start + pinpoint['pdfPhysicalPage1Based'] - 1)
    for page in scope['renderedAndVisuallyCheckedPdfPages1Based']:
        if page != 1 and page not in inspected:
            errors.append('C11_UNINSPECTED_RENDERED_PAGE')
    findings = index(followup['formalFindings'], 'findingId', set(contract['findingBindings']), 'NF')
    for fid, row in findings.items():
        expect(fid + '.binding', {key: value for key, value in row.items() if key != 'summaryKo'},
               contract['findingBindings'].get(fid))
        if row['pdfPhysicalPage1Based'] not in inspected:
            errors.append(fid + ':C11_UNINSPECTED_FINDING_PAGE')
        expect(fid + '.printedPage', row['printedPage'], print_start + row['pdfPhysicalPage1Based'] - 1)
    return sorted(set(errors))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path', nargs='?', type=Path, default=DEFAULT_C11)
    parser.add_argument('--bundle', type=Path, default=DEFAULT_INPUT)
    parser.add_argument('--revision', type=Path, default=DEFAULT_REVISION)
    args = parser.parse_args(argv)
    try:
        errors = validate_c11(load_json(args.path), args.bundle, args.revision)
    except (OSError, ValueError, RecursionError) as exc:
        print(f'QNET_C11_INVALID_INPUT: {exc}', file=sys.stderr)
        return 2
    if errors:
        print('\n'.join(errors), file=sys.stderr)
        return 1
    print('QNET_C11_VALID: references=4 rights=4 claims=4 findings=3 M11/M21; '
          'baselineUnchanged=true; wholePaperVerified=false; publication=HOLD; officialMappingsCreated=0')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
