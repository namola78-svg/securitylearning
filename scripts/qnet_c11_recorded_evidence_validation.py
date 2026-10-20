"""Validate recorded C11 evidence and partial paper-reading boundaries offline.

Does not download a PDF, reproduce observations, prove a theorem, or grant rights.
"""
from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path
from typing import Any

try:
    from .qnet_review_validation import ROOT, DEFAULT_INPUT, TEXT, NULL, RIGHTS, array, const, obj, load_json, schema_errors, _digest, validate_review
    from .qnet_recorded_snapshot_validation import DEFAULT_RECOMPARISON, IDENTITY, exact_array, validate_recomparison
except ImportError:
    from qnet_review_validation import ROOT, DEFAULT_INPUT, TEXT, NULL, RIGHTS, array, const, obj, load_json, schema_errors, _digest, validate_review
    from qnet_recorded_snapshot_validation import DEFAULT_RECOMPARISON, IDENTITY, exact_array, validate_recomparison

DEFAULT_C11 = ROOT / 'ontology/QNET_INFO_PROCESS_ENGINEER_C11_EVIDENCE_20261020.json'
# Independently fetched original supplement at commit 8a557302..., blob cbe6e7cf...
# This recorded history is not regenerated from the current candidate input.
INITIAL_DIGEST = 'aa4247ae6ea1c1b69e19c6817e5a8febc6875a48412935f56653e36523d3f7c1'
INITIAL_BLOB = 'cbe6e7cf883a1629969562048af0bde9953a95bb'
CORE_BLOB = '7dec2d2a4ea4c0e03d505befe46249994815b4e0'
REVISION_BLOB = '995bd341227f8085f5abafc5e647b427ad34dc98'
PAPER_SHA256 = '95d888900d75c7b48428ad7836d5418e4c739e5c808a7d52245d1de969c95a70'
PAPER_URL = 'https://s3.us.cloud-object-storage.appdomain.cloud/res-files/500-tods77.pdf'
INSPECTION_ID = 'C11-FAGIN-BODY-20261020-01'
PAPER_REF = 'C11-REF04'
EXTRA_FIELDS = ('paperBodyFollowups', 'currentPaperReadingSummary')
CONFLICT_DECISION = 'DO_NOT_USE_ARCHIVED_VENDOR_CLAIM_AS_FORMAL_DEFINITION'


def c11_schema() -> dict:
    rights_actions = obj({k: NULL for k in ('store', 'transform', 'display', 'redistribute', 'commercialUse')})
    publication = obj({
        'author': const('Ronald Fagin'),
        'title': const('Multivalued Dependencies and a New Normal Form for Relational Databases'),
        'journal': const('ACM Transactions on Database Systems'), 'volume': const(2), 'issue': const(3),
        'month': const('1977-09'), 'printedPages': const('262–278')})
    acquisition = obj({
        'publisherUrlAttempted': const('https://dl.acm.org/doi/pdf/10.1145/320557.320571'),
        'publisherFetchResult': const('NO_BODY_RETURNED'), 'authorPapersPage': const('https://ronfagin.com/papers/'),
        'authorPageEntryTitle': const('Multivalued dependencies and a new normal form for relational databases'),
        'linkedPdfUrl': const(PAPER_URL), 'sourceRole': const('AUTHOR_LINKED_PAPER_COPY'),
        'fileBasename': const('500-tods77.pdf'), 'fileSizeBytes': const(1288349),
        'fileSha256': const(PAPER_SHA256), 'pdfPageCount': const(17), 'pdfHeaderVerified': const(True),
        'titleAuthorAndImprintObserved': const(True), 'publication': publication, 'identityLimit': TEXT,
        'preservation': obj({'fileName': const('fagin-tods77.pdf'), 'retainedForInternalReview': const(True)})})
    pinpoint = obj({'section': TEXT, 'printedPage': {'type': 'integer'},
                    'pdfPhysicalPage1Based': {'type': 'integer'}, 'purpose': TEXT})
    reading = obj({
        'inspectionStatus': const('SELECTED_BODY_DEFINITIONS_READ_AND_VISUALLY_CHECKED'),
        'textExtractionMethods': {**exact_array(TEXT, 2), 'const': ['web PDF text retrieval', 'pypdf selected-page extraction']},
        'bodySectionsRead': {**exact_array(TEXT, 2), 'const': [
            '2. Definition of Multivalued Dependencies: definition and notation assumptions',
            '3. A New Normal Form: BCNF/4NF definitions and Theorem 2 statement']},
        'pinpoints': exact_array(pinpoint, 3),
        'renderedAndVisuallyCheckedPdfPages1Based': {**exact_array({'type': 'integer'}, 3), 'const': [1, 4, 6]},
        'allPaperPagesRead': const(False), 'proofsIndependentlyValidated': const(False),
        'algorithmsExecuted': const(False), 'caution': TEXT})
    finding = obj({'findingId': TEXT,
        'kind': {'type': 'string', 'enum': ['PRIMARY_BODY_DEFINITION_OBSERVED', 'THEOREM_STATEMENT_OBSERVED_NOT_INDEPENDENT_PROOF']},
        'section': TEXT, 'printedPage': const(267), 'pdfPhysicalPage1Based': const(6),
        'summaryKo': TEXT, 'isOfficialExamScopeAssertion': const(False)})
    use_scope = obj({'sameWorkRightsSubjectRef': const(PAPER_REF), 'resourceUrl': const(PAPER_URL),
        'intendedUse': TEXT, **RIGHTS, 'verifiedRightsHolder': NULL, 'licenseOrPermissionBasis': NULL,
        'allowedActions': rights_actions, **{k: NULL for k in ('territory', 'expiresOn', 'reviewer', 'decision', 'permissionEvidence')},
        'note': TEXT})
    followup = obj({
        'inspectionId': const(INSPECTION_ID), 'checkedOn': const('2026-10-20'), 'timeZone': const('Asia/Seoul'),
        'baselineCommit': const('8a55730295f5958eeb6bee51dd6a7c7cd79ce7ff'), 'baselineSupplementBlobSha': const(INITIAL_BLOB),
        'existingReferenceId': const(PAPER_REF), 'priorInspectionStatus': const('ABSTRACT_BODY_READ_FULL_PAPER_UNVERIFIED'),
        **IDENTITY, 'acquisition': acquisition, 'readingScope': reading, 'formalFindings': exact_array(finding, 3),
        'notationLimit': TEXT,
        'conflictHandling': obj({'existingConflictRef': const('C11-CONFLICT01'),
            'decisionPreserved': const(CONFLICT_DECISION), 'additionalSupport': TEXT, 'upstreamCorrectionVerified': const(False)}),
        'remainingUnverified': array(TEXT, 5),
        'copyrightNoticeObservation': obj({'organizationObserved': const('Association for Computing Machinery'),
            'yearObserved': const(1977), 'pdfPhysicalPage1Based': const(1), 'noticeSummaryKo': TEXT,
            'isGrantApplicabilityVerified': const(False)}), 'fileUseScopeReview': use_scope,
        'changeBoundary': obj({**{k: const(0) for k in ('newConcepts', 'definitionsChanged', 'canonicalWrites',
            'officialMappingsCreated', 'mappingPromotions', 'boundaryAdoptions', 'relationAdoptions')},
            'pdfAddedToGit': const(False), 'sourceImagesAddedToGit': const(False)}), 'publicationDecision': const('HOLD'),
        'validation': obj({'checkedOn': const('2026-10-20'), 'checksPassed': const(16),
            'checks': exact_array(TEXT, 16), 'scopeLimit': TEXT})})
    # Historical objects below are sealed in full by INITIAL_DIGEST before use.
    # Their open type here does not permit additions or edits to pass validation.
    historical_objects = ('reviewAssignment', 'baseline', 'definitionSnapshot', 'boundarySnapshot', 'relationSnapshot',
        'terminologyComparison', 'sourceConflictReview', 'officialSourceContext', 'editorialConclusion',
        'derivedEditorialContentRights', 'changeBoundary', 'validation')
    fields = {k: {'type': 'object'} for k in historical_objects}
    fields.update({k: {'type': 'array'} for k in ('technicalReferences', 'claimComparisons', 'mappingComparisons', 'rightsReviews')})
    fields.update({
        'format': const('REVIEW_ONLY_C11_EVIDENCE_SUPPLEMENT'), 'formatRevision': const(1),
        'checkedOn': const('2026-10-20'), 'timeZone': const('Asia/Seoul'),
        'authoringMethod': const('AI_DELEGATED_SOURCE_COMPARISON'), 'referenceNamespace': TEXT,
        'publicationDecision': const('HOLD'), 'paperBodyFollowups': exact_array(followup, 1),
        'currentPaperReadingSummary': obj({'referenceId': const(PAPER_REF), 'latestInspectionId': const(INSPECTION_ID),
            'selectedBodyRead': const(True), 'wholePaperVerified': const(False), 'pdfAcquired': const(True),
            'originalReferenceEntryPreserved': const(True), 'formalScope': TEXT,
            'copyrightReuseAuthorized': const(False), 'publicationDecision': const('HOLD')})})
    return obj(fields)


def _blob(raw: bytes) -> str:
    return hashlib.sha1(b'blob ' + str(len(raw)).encode('ascii') + b'\0' + raw).hexdigest()


def validate_c11(data: Any, core_path: Path = DEFAULT_INPUT,
                 revision_path: Path = DEFAULT_RECOMPARISON) -> list[str]:
    errors = schema_errors(data, c11_schema())
    if errors:
        return sorted(set(errors))
    initial = {k: v for k, v in data.items() if k not in EXTRA_FIELDS}
    if _digest(initial) != INITIAL_DIGEST:
        return ['C11_INITIAL_SUPPLEMENT_HISTORY_CHANGED']
    for name, path, expected in (('core', core_path, CORE_BLOB), ('revision', revision_path, REVISION_BLOB)):
        if _blob(path.read_bytes()) != expected:
            errors.append(name + ':C11_BASELINE_BYTES_CHANGED')
    if errors:
        return errors
    core, revision = load_json(core_path), load_json(revision_path)
    base_errors = validate_review(core) + validate_recomparison(revision)
    if base_errors:
        return ['C11_BASELINE_INVALID'] + base_errors

    def expect(label: str, actual: Any, expected: Any) -> None:
        if _digest(actual) != _digest(expected):
            errors.append(label + ':C11_REFERENCE_OR_SNAPSHOT_MISMATCH')

    # Connect the preserved history to the actual input bundles, not self-declared snapshots.
    expect('C11', data['definitionSnapshot'], next(c for c in revision['conceptCandidates'] if c['candidateId'] == 'C11'))
    expect('BR02', data['boundarySnapshot'], next(b for b in core['editorialReviewRounds'][0]['boundaryProposals'] if b['proposalId'] == 'BR02'))
    expect('R04', data['relationSnapshot'], next(r for r in revision['conceptRelationCandidates'] if r['relationCandidateId'] == 'R04'))
    mappings = {m['mappingCandidateId']: m for m in revision['mappingCandidates']}
    for row in data['mappingComparisons']:
        original = mappings[row['mappingCandidateRef']]
        for key, baseline_key in (('candidateRef', 'candidateConceptRef'), ('sourceId', 'sourceId'),
            ('sourceLocatorFromBaseline', 'sourceLocator'), ('sourceSha256FromBaseline', 'sourceSha256FromBaseline'),
            ('effectiveStartInclusive', 'effectiveStartInclusive'), ('effectiveEndInclusive', 'effectiveEndInclusive')):
            expect(row['mappingCandidateRef'] + '.' + key, row[key], original[baseline_key])
    references = {r['referenceId']: r for r in data['technicalReferences']}
    rights = {r['rightsSubjectRef']: r for r in data['rightsReviews']}
    followup = data['paperBodyFollowups'][0]
    expect('paper.priorStatus', followup['priorInspectionStatus'], references[PAPER_REF]['inspectionStatus'])
    expect('paper.rightsSubject', followup['fileUseScopeReview']['sameWorkRightsSubjectRef'], rights[PAPER_REF]['rightsSubjectRef'])
    expect('paper.conflict', followup['conflictHandling']['existingConflictRef'], data['sourceConflictReview']['conflictId'])
    expect('paper.conflictDecision', followup['conflictHandling']['decisionPreserved'], data['sourceConflictReview']['editorialDecision'])
    expected_pages = {4: ('2', 265), 6: ('3', 267), 7: ('3', 268)}
    pinpoints = followup['readingScope']['pinpoints']
    pages = [p['pdfPhysicalPage1Based'] for p in pinpoints]
    if len(pages) != 3 or set(pages) != set(expected_pages):
        errors.append('C11_PAPER_PINPOINT_SET_CHANGED')
    for p in pinpoints:
        page = p['pdfPhysicalPage1Based']
        expect('paper.pinpoint', [p['section'], p['printedPage']], expected_pages.get(page))
        if p['printedPage'] != 261 + page:
            errors.append('C11_PRINTED_PDF_PAGE_OFFSET_CHANGED')
    findings = followup['formalFindings']
    ids = [f['findingId'] for f in findings]
    if len(ids) != 3 or set(ids) != {'NF01', 'NF02', 'NF03'}:
        errors.append('C11_FORMAL_FINDING_ID_SET_CHANGED')
    for f in findings:
        theorem = f['findingId'] == 'NF03'
        expect(f['findingId'] + '.kind', f['kind'], 'THEOREM_STATEMENT_OBSERVED_NOT_INDEPENDENT_PROOF' if theorem else 'PRIMARY_BODY_DEFINITION_OBSERVED')
        expect(f['findingId'] + '.section', f['section'], '3, Theorem 2' if theorem else '3')
        if f['pdfPhysicalPage1Based'] not in followup['readingScope']['renderedAndVisuallyCheckedPdfPages1Based']:
            errors.append('C11_FINDING_PAGE_NOT_VISUALLY_CHECKED')
    return sorted(set(errors))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path', nargs='?', type=Path, default=DEFAULT_C11)
    parser.add_argument('--bundle', type=Path, default=DEFAULT_INPUT)
    parser.add_argument('--revision', type=Path, default=DEFAULT_RECOMPARISON)
    args = parser.parse_args(argv)
    try:
        errors = validate_c11(load_json(args.path), args.bundle, args.revision)
    except (OSError, ValueError, RecursionError) as exc:
        print(f'QNET_C11_RECORDED_EVIDENCE_INVALID_INPUT: {exc}', file=sys.stderr)
        return 2
    if errors:
        print('\n'.join(errors), file=sys.stderr)
        return 1
    print('QNET_C11_RECORDED_EVIDENCE_VALID: references=4 rights=4 mappings=M11/M21; selectedBodyFindings=3; wholePaperVerified=false; canonicalApprovals=0; publication=HOLD')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
