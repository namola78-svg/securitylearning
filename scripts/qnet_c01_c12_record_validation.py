"""Read-only checks for pinned C01 evidence and C12 structured transcription.

Checks supplied records and Markdown, never NASA/POSIX/Q-net source bodies,
reviewer identity, semantic truth, canonical authority or permission to reuse.
The versioned contract is not regenerated from candidate input at runtime.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

try:
    from .qnet_review_validation import ROOT, load_json, _digest, git_blob_sha
    from .qnet_c12_current_context_validation import validate_c12_current, c12_context_errors
except ImportError:
    from qnet_review_validation import ROOT, load_json, _digest, git_blob_sha
    from qnet_c12_current_context_validation import validate_c12_current, c12_context_errors

PREFIX = 'ontology/QNET_INFO_PROCESS_ENGINEER_'
C01 = PREFIX + 'C01_EVIDENCE_20261021.json'
C12 = PREFIX + 'C12_DRAFT2_BOUNDARY_REVIEW_20261021.json'
REVISION = PREFIX + 'REVISED_DRAFTS_20261020.json'
REVISION_MD = REVISION.replace('.json', '.md')
SUPPLEMENT = PREFIX + 'C12_EVIDENCE_20261020.json'
C01_MD = C01.replace('.json', '.md')
CONTRACT = ROOT / 'ontology/qnet-c01-c12-record-boundaries-v1.json'
FIXTURE = ROOT / 'ontology/fixtures/qnet-c01-c12-records-20261021.json'
BOUNDARY_HEADING = '## C12 draft-2 독립 경계 재대조 · 2026-10-21'
STRUCTURED_HEADING = '## C12 경계 검토 구조화 후속 기록 · 2026-10-21'


def indexed(rows, key):
    """Never let duplicate identifiers silently overwrite a record."""
    if not isinstance(rows, list) or any(not isinstance(r, dict) or key not in r for r in rows):
        raise ValueError('invalid collection: ' + key)
    result = {r[key]: r for r in rows}
    if len(result) != len(rows):
        raise ValueError('duplicate identifier: ' + key)
    return result


def record_errors(c01, c12, revision, supplement, markdown, prior_markdown):
    """Cross-bind snapshots, scoped evidence and history, then seal all prose.

Identity checking of the actual bytes is an additional independent CLI layer.
No check mutates the records or creates an approval artifact.
"""
    contract = load_json(CONTRACT)
    errors = []

    def same(label, actual, expected):
        if _digest(actual) != _digest(expected):
            errors.append(label + ':RECORD_BINDING_MISMATCH')

    def authority_boundaries(value, path):
        if isinstance(value, list):
            for i, item in enumerate(value):
                authority_boundaries(item, path + f'[{i}]')
        elif isinstance(value, dict):
            for key, item in value.items():
                label = path + '.' + key
                if key in ('isHumanPersonalAttestation', 'personalHumanAttestation',
                           'isCanonicalApproval', 'humanExpertApproval'):
                    same(label, item, False)
                if key in ('canonicalConceptId', 'officialExamItemId', 'expertReviewer',
                           'expertDecision', 'permissionEvidence', 'verifiedRightsHolder'):
                    same(label, item, None)
                if key == 'rightsStatus':
                    same(label, item, 'UNKNOWN')
                if key == 'publicationDecision':
                    same(label, item, 'HOLD')
                authority_boundaries(item, label)

    authority_boundaries(c01, 'C01')
    authority_boundaries(c12, 'C12')

    # Seal entire top-level fields, including unknown nested authority claims.
    # These are manually reviewed frozen observations, not a general NLP filter.
    for path, data in ((C01, c01), (C12, c12)):
        expected = contract['recordFieldDigests'][path]
        if not isinstance(data, dict):
            errors.append(path + ':OBJECT_REQUIRED')
            continue
        same(path + '.fields', sorted(data), sorted(expected))
        for key, fingerprint in expected.items():
            if _digest(data.get(key)) != fingerprint:
                errors.append(path + '.' + key + ':FROZEN_RECORDED_FIELD_CHANGED')
    try:
        errors.extend(c12_context_errors(revision, supplement))
        concepts = indexed(revision['conceptCandidates'], 'candidateId')
        mappings = indexed(revision['mappingCandidates'], 'mappingCandidateId')
        sources = indexed(revision['officialSources'], 'sourceId')
        body_rounds = indexed(revision['sourceBodyRecomparisonRounds'], 'reviewRoundId')
        definition_rounds = indexed(revision['definitionRevisionRounds'], 'reviewRoundId')
        body = body_rounds[c12['baseline']['qnetBodyRoundRef']]
        definition_round = definition_rounds[c12['baseline']['definitionRevisionRoundRef']]
        observations = indexed(body['records'], 'mappingCandidateRef')

        same('C01.baseline', c01['baseline'], {
            'repository': 'namola78-svg/securitylearning', 'commit': contract['baselineCommit'],
            'bundlePath': REVISION, 'bundleBlobSha': contract['inputs'][REVISION],
            'bundleRevision': revision['bundleRevision'], 'candidateRef': 'C01'})
        same('C12.baseline.commit', c12['baseline']['commit'], contract['baselineCommit'])
        same('C12.baseline.bundle', c12['baseline']['revisedBundle'],
             {'path': REVISION, 'blobSha': contract['inputs'][REVISION]})
        same('C12.baseline.markdown', {k: c12['baseline']['markdown'][k] for k in ('path', 'blobSha')},
             contract['priorMarkdown'])
        same('C12.baseline.supplement', c12['baseline']['c12Evidence'], {
            'path': SUPPLEMENT, 'blobSha': contract['inputs'][SUPPLEMENT],
            'followupId': supplement['bodyFollowups'][0]['id']})
        same('C01.definitionSnapshot', c01['definitionSnapshot'], concepts['C01'])
        same('C12.conceptSnapshot', c12['conceptSnapshot'], concepts['C12'])
        same('C01.mappingSnapshots', c01['mappingSnapshots'], [mappings[mid] for mid in ('M01', 'M27', 'M33')])
        same('globalReferences', len(revision['technicalDefinitionReferences']), 18)
        same('baselineRights', len(revision['rightsReviewItems']), 20)

        refs = indexed(c01['references'], 'localReferenceId')
        rights = indexed(c01['rightsReviews'], 'localReferenceId')
        claims = indexed(c01['claimComparisons'], 'claimId')
        coverage = indexed(c01['coverageMatrix'], 'scopeKey')
        same('C01.localReferenceIds', sorted(refs), ['C01-REF-01', 'C01-REF-02'])
        same('C01.rightsIds', sorted(rights), sorted(refs))
        same('C01.claimIds', sorted(claims), [f'C01-SC{i:02}' for i in range(1, 6)])
        same('C01.coverageIds', sorted(coverage), sorted([
            'PLATFORM_FUNCTION', 'PLATFORM_PERFORMANCE', 'OPERATING_SYSTEM', 'NETWORK', 'DBMS', 'BUSINESS_CONVERGENCE']))
        for key, row in coverage.items():
            same('C01.' + key + '.status', row['status'],
                 'UNVERIFIED_IN_READ_SCOPE' if key == 'BUSINESS_CONVERGENCE' else 'PARTIAL_CONTEXT_ONLY')
            same('C01.' + key + '.officialScope', row['isOfficialScopeDecision'], False)
            for claim_id in row['claimIds']:
                same('C01.coverageClaimRef', claim_id in claims, True)
        for claim in claims.values():
            for ref_id in claim['referenceIds']:
                same('C01.claimReference', ref_id in refs, True)
        global_refs = indexed(revision['technicalDefinitionReferences'], 'basisId')
        same('C01.B15.existingReference', refs['C01-REF-01']['existingGlobalReferenceRef'], 'B15')
        same('C01.B15.url', refs['C01-REF-01']['requestedUrl'], global_refs['B15']['url'])
        for rid, ref in refs.items():
            capture, previous = ref['responseCapture'], ref['earlierResponseCapture']
            same(rid + '.hashComparison', ref['sameResponseHashAcrossTwoRequests'], capture['sha256'] == previous['sha256'])
            same(rid + '.responseStatus', capture['httpStatus'], 200)
            same(rid + '.sourceRightsUrl', rights[rid]['sourceUrl'], ref['requestedUrl'])
            for flag in ('fullDocumentRead', 'referencedUnderlyingStandardsRead',
                         'normativeCurrentEditionVerified', 'publisherChecksumVerified', 'fullBodyRetainedInGit'):
                same(rid + '.' + flag, ref[flag], False)
            same(rid + '.sourceIdentityInMarkdown', ref['requestedUrl'] in markdown[C01_MD], True)
            same(rid + '.responseHashInMarkdown', capture['sha256'] in markdown[C01_MD], True)
            same(rid + '.previousHashInMarkdown', previous['sha256'] in markdown[C01_MD], True)
        same('C01.SRS.sameSize', refs['C01-REF-02']['responseCapture']['bytes'], refs['C01-REF-02']['earlierResponseCapture']['bytes'])
        same('C01.SRS.hashChanged', refs['C01-REF-02']['sameResponseHashAcrossTwoRequests'], False)
        same('C01.definitionScopeUnapproved', c01['definitionAssessment']['definitionScopeApproved'], False)
        same('C01.definitionUnchanged', c01['definitionAssessment']['adoptedDefinitionChange'], False)
        same('C01.QnetNotReread', c01['mappingEffect']['qnetBodiesRereadInThisPass'], False)

        # Reused observations do not acquire the epistemic status of a fresh read.
        same('C12.recordingMode', c12['provenance']['recordingMode'], 'STRUCTURED_TRANSCRIPTION_OF_PRIOR_MARKDOWN_REVIEW')
        for flag in ('freshQnetBodyReadThisRecordingStep', 'freshPosixBodyReadThisRecordingStep',
                     'freshBashBodyReadThisRecordingStep', 'pdfRehashed'):
            same('C12.' + flag, c12['provenance'][flag], False)
        posix = indexed(supplement['bodyFollowups'][0]['references'], 'localReferenceId')
        transcribed = indexed(c12['posixEvidenceSnapshots'], 'localReferenceId')
        same('C12.posixIds', sorted(transcribed), sorted(posix))
        for rid, row in transcribed.items():
            keys = ('localReferenceId', 'requestedUrl', 'bytes', 'sha256', 'editionObserved', 'sectionsRead')
            same(rid + '.sourceSnapshot', {k: row[k] for k in keys}, {k: posix[rid][k] for k in keys})
            same(rid + '.priorMarkdownOrigin', row['priorMarkdownRecheck']['sourceMarkdownRoundRef'], c12['reviewRoundId'])
            same(rid + '.notFreshRetrieval', row['priorMarkdownRecheck']['newRetrievalInThisRecordingStep'], False)
            same(rid + '.hashInPriorMarkdown', row['sha256'] in prior_markdown, True)
        records = indexed(c12['mappingRecords'], 'mappingCandidateRef')
        same('C12.mappingIds', sorted(records), ['M12', 'M22'])
        old = indexed(definition_round['previousMappingSnapshots'], 'mappingCandidateId')
        for mid, record in records.items():
            actual = mappings[mid]
            for key in ('sourceId', 'sourceLocator', 'effectiveStartInclusive', 'effectiveEndInclusive'):
                same(mid + '.' + key, record[key], actual[key])
            same(mid + '.historicalPdfHash', record['sourceSha256ForHistoryOnly'], actual['sourceSha256FromBaseline'])
            same(mid + '.snapshotState', record['actualMappingStateSnapshot'],
                 {k: actual[k] for k in record['actualMappingStateSnapshot']})
            same(mid + '.actualState', [actual['mappingStage'], actual['matchKind']], ['PROPOSED', 'UNRESOLVED'])
            same(mid + '.sourceUrl', observations[mid]['sourceEvidenceOrigin']['url'], sources[actual['sourceId']]['url'])
            observation = record['sourceObservation']
            same(mid + '.observationKind', observation['epistemicKind'], 'REUSED_SOURCE_OBSERVATION')
            same(mid + '.notFreshRead', observation['bodyReadThisRecordingStep'], False)
            same(mid + '.noPdfByteBinding', observation['pdfByteHashBindingEstablishedThisRecordingStep'], False)
            same(mid + '.leaf', observation['observedLeafRaw'], observations[mid]['observedLeafRaw'])
            same(mid + '.siblings', observation['observedSiblingLeavesRaw'], observations[mid]['observedSiblingLeavesRaw'])
            same(mid + '.sourceObservationText', observation['textKo'], observations[mid]['sourceObservationKo'])
            history = record['recommendationHistory']
            same(mid + '.draft1', history['draft1']['assessment'], old[mid]['revisionProvenance']['priorDelegatedAssessment'])
            same(mid + '.draft2Before', history['draft2BeforeBodyComparison'], observations[mid]['priorRevisionAssessmentFromBaseline'])
            same(mid + '.draft2After', history['draft2AfterBodyComparison'], actual['revisionAssessment'])
            same(mid + '.historyNotAdopted', history['historicalRecommendationsAdoptedAsCurrent'], False)
            same(mid + '.recommendation', record['interpretation']['recommendedMatchKind'], 'UNRESOLVED')
        same('C12.wordingComparison', c12['editionWordingComparison']['comparisonSnapshot'], body['wordingComparisons'][0])
        same('C12.B18.history', c12['posixBashSeparation']['historicalB18ReferenceSnapshot'], supplement['technicalReference'])

        # Parse the old Markdown table and bind both fact and interpretation.
        section = prior_markdown.split(BOUNDARY_HEADING, 1)[1]
        same('C12.priorSectionPreserved', markdown[REVISION_MD].split(BOUNDARY_HEADING, 1)[1].split(STRUCTURED_HEADING, 1)[0].strip(), section.strip())
        table = {}
        for line in section.splitlines():
            cells = [c.strip() for c in line.split('|')[1:-1]]
            if len(cells) == 3:
                table[cells[0]] = cells[1:]
        boundaries = indexed(c12['definitionBoundaryRecords'], 'boundary')
        same('C12.boundaryCount', len(boundaries), 6)
        for name, record in boundaries.items():
            same('C12.boundary.' + name, [record['priorSelectedSectionObservation']['textKo'], record['editorialAssessment']['textKo']], table.get(name))
        same('C12.blankInputUnresolved', boundaries['빈 입력·실행 성공']['resolution'], 'UNRESOLVED')
        same('C12.structuredJsonLinked', Path(C12).name in markdown[REVISION_MD].split(STRUCTURED_HEADING, 1)[1], True)
        same('C01.definitionInMarkdown', concepts['C01']['definitionKo'] in markdown[C01_MD], True)
        for label, data in (('C01', c01), ('C12', c12)):
            for field, value in data['changeBoundary'].items():
                if field in ('canonicalWrites', 'officialMappingsCreated', 'mappingPromotions', 'personalHumanAttestations', 'canonicalApprovals'):
                    same(label + '.' + field, value, 0)
            same(label + '.publication', data['publicationDecision'], 'HOLD')
    except (KeyError, TypeError, IndexError, ValueError, AttributeError) as exc:
        errors.append('MALFORMED_RECORDED_BINDING:' + str(exc))
    return sorted(set(errors))


def validate_files(source_root, prior_root):
    contract = load_json(CONTRACT)
    errors = []
    for path, sha in contract['inputs'].items():
        if git_blob_sha((source_root / path).read_bytes()) != sha:
            errors.append(path + ':INPUT_BLOB_MISMATCH')
    prior_path = prior_root / contract['priorMarkdown']['path']
    if git_blob_sha(prior_path.read_bytes()) != contract['priorMarkdown']['blobSha']:
        errors.append('PRIOR_MARKDOWN_BLOB_MISMATCH')
    # Run the old gates too; their historical source/worksheet/C11/C12 are unchanged.
    errors.extend(validate_c12_current(source_root))
    errors.extend(record_errors(load_json(source_root / C01), load_json(source_root / C12),
        load_json(source_root / REVISION), load_json(source_root / SUPPLEMENT),
        {p: (source_root / p).read_text(encoding='utf-8') for p in contract['inputs'] if p.endswith('.md')},
        prior_path.read_text(encoding='utf-8')))
    return sorted(set(errors))


def report_destination(report, source_root, prior_root):
    """Reports must be new files outside both read-only input checkouts."""
    if report.is_symlink():
        raise ValueError('report destination must not be a symbolic link')
    destination = report.resolve()
    for root in (source_root, prior_root):
        if destination.is_relative_to(root.resolve()):
            raise ValueError('report destination must be outside both input directories')
    if destination.exists():
        raise ValueError('report destination already exists; choose a new path')
    return destination


def write_report(report, source_root, prior_root, result):
    """Recheck the boundary and exclusively create; never truncate an old file."""
    destination = report_destination(report, source_root, prior_root)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open('x', encoding='utf-8') as output:
        output.write(json.dumps(result, ensure_ascii=False, indent=2) + '\n')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source_root', type=Path)
    parser.add_argument('prior_root', type=Path)
    parser.add_argument('--report', type=Path)
    args = parser.parse_args(argv)
    try:
        if args.report:
            report_destination(args.report, args.source_root, args.prior_root)
        errors = validate_files(args.source_root, args.prior_root)
    except (OSError, ValueError, RuntimeError) as exc:
        print('QNET_C01_C12_RECORD_INVALID_INPUT: ' + str(exc), file=sys.stderr)
        return 2
    contract = load_json(CONTRACT)
    result = {'status': 'FAIL' if errors else 'PASS', 'sourceCommit': contract['sourceCommit'],
        'baselineCommit': contract['baselineCommit'], 'inputBlobs': contract['inputs'],
        'priorMarkdown': contract['priorMarkdown'], 'errors': errors,
        'scopes': ['C01 partial evidence and unchanged snapshots', 'C12 structured transcription and preserved history'],
        'historicalReportedChecks': {'C01': 26, 'C12StructuredRecord': 36},
        'historicalCountsAreIndependentTestResults': False,
        'wholeRevisionValidated': False, 'sourcesReacquired': False, 'sourceBodiesIndependentlyVerified': False,
        'personalHumanApprovals': 0, 'canonicalApprovals': 0, 'officialMappingsCreated': 0,
        'reusePermissionsGranted': 0, 'publicationDecision': 'HOLD'}
    if args.report:
        try:
            write_report(args.report, args.source_root, args.prior_root, result)
        except (OSError, ValueError, RuntimeError) as exc:
            print('QNET_C01_C12_REPORT_WRITE_ERROR: ' + str(exc), file=sys.stderr)
            return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if errors else 0


if __name__ == '__main__':
    raise SystemExit(main())
