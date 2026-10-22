"""Check a pinned, recorded C12 transition without upgrading source or approval claims.

The historical inputs stay intact. This does not retrieve standards/Q-net or
validate the meaning of the whole newer revision.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

try:
    from .qnet_review_validation import ROOT, load_json, _digest, git_blob_sha
    from .qnet_supplement_validation import DEFAULT_SUPPLEMENT, validate_supplement
    from .qnet_recorded_snapshot_validation import DEFAULT_RECOMPARISON
    from .qnet_c11_current_context_validation import validate_current_context, context_errors
except ImportError:
    from qnet_review_validation import ROOT, load_json, _digest, git_blob_sha
    from qnet_supplement_validation import DEFAULT_SUPPLEMENT, validate_supplement
    from qnet_recorded_snapshot_validation import DEFAULT_RECOMPARISON
    from qnet_c11_current_context_validation import validate_current_context, context_errors

CONTRACT_PATH = ROOT / 'ontology/qnet-c12-current-context-v1.json'
FIXTURE_PATH = ROOT / 'ontology/fixtures/qnet-c12-current-context-20261021.json'
DEFINITION_ROUND = 'C12-EDITORIAL-REVISION-20261020-01'
BODY_ROUND = 'official-viewer-c12-draft2-20261020-01'
FOLLOWUP = 'C12-POSIX-BODY-20261020-01'
TARGETS = {'M12', 'M22'}


def recorded_fixture() -> tuple[dict, dict]:
    """Reconstruct the frozen source fixture from preserved history, never the live input."""
    fixture = load_json(FIXTURE_PATH)
    revision = load_json(DEFAULT_RECOMPARISON)
    revision['conceptCandidates'] = [fixture['concept'] if r['candidateId'] == 'C12' else r
                                     for r in revision['conceptCandidates']]
    for row in revision['mappingCandidates']:
        if row['mappingCandidateId'] in TARGETS:
            row['revisionAssessment'] = fixture['mappingAssessments'][row['mappingCandidateId']]
    for key, value in fixture['revisionPatch'].items():
        if key == 'sourceBodyRecomparisonRounds':
            revision[key] += value
        else:
            revision[key] = value
    return revision, fixture['supplement']


def c12_context_errors(current: Any, supplement: Any) -> list[str]:
    contract = load_json(CONTRACT_PATH)
    history = load_json(DEFAULT_RECOMPARISON)
    if not isinstance(current, dict) or not isinstance(supplement, dict):
        return ['C12_CURRENT_OBJECTS_REQUIRED']
    errors = context_errors(current, history)  # Reuse source/rights/counter and collection-ID gates.
    if set(current) != set(history) | {'definitionRevisionRounds', 'currentDefinitionRevisionSummary'}:
        errors.append('C12_CURRENT_ROOT_FIELDS_CHANGED')
    if _digest(supplement) != contract['supplementDigest']:
        errors.append('C12_CURRENT_SUPPLEMENT_RECORD_CHANGED')

    def index(key: str, id_key: str) -> dict:
        rows = current.get(key)
        if not isinstance(rows, list) or any(not isinstance(r, dict) or not isinstance(r.get(id_key), str) for r in rows):
            errors.append(key + ':C12_INVALID_RECORDS')
            return {}
        ids = [r[id_key] for r in rows]
        if len(ids) != len(set(ids)):
            errors.append(key + ':C12_DUPLICATE_ID')
        return {r[id_key]: r for r in rows}

    concepts = index('conceptCandidates', 'candidateId')
    mappings = index('mappingCandidates', 'mappingCandidateId')
    scopes = {k: current.get(k) for k in contract['scopeDigests'] if k not in ('C12', 'M12', 'M22')}
    scopes['C12'] = concepts.get('C12')
    for mid in TARGETS:
        scopes[mid] = mappings.get(mid, {}).get('revisionAssessment')
    # These are versioned recorded observations, including prose and unknown fields.
    # Never regenerate expected fingerprints from the input at validation time.
    for key, expected in contract['scopeDigests'].items():
        if _digest(scopes[key]) != expected:
            errors.append(key + ':C12_RECORDED_SCOPE_CHANGED')
    if errors:
        return sorted(set(errors))

    def same(label: str, actual: Any, expected: Any) -> None:
        if _digest(actual) != _digest(expected):
            errors.append(label + ':C12_BINDING_MISMATCH')

    initial = {k: v for k, v in supplement.items() if k not in ('bodyFollowups', 'currentReadingSummary')}
    errors.extend(validate_supplement(initial))
    same('originalSupplement', initial, load_json(DEFAULT_SUPPLEMENT))
    followup = supplement['bodyFollowups'][0]
    refs = {r['localReferenceId']: r for r in followup['references']}
    rights = {r['localReferenceId']: r for r in followup['rightsReviews']}
    same('localReferenceIds', sorted(refs), ['C12-POSIX-01', 'C12-POSIX-02', 'C12-POSIX-03'])
    same('localRightsIds', sorted(rights), sorted(refs))
    same('followup', followup['id'], FOLLOWUP)
    concept = concepts['C12']
    same('definition', [concept['definitionRevision'], concept['definitionKo']],
         ['draft-2', followup['definitionAssessment']['editorialProposalOnly']])
    same('supplementBlob', concept['supplementalDefinitionEvidence']['blobSha'], contract['supplementBlobSha'])
    same('localReferences', concept['supplementalDefinitionEvidence']['localReferenceIds'], sorted(refs))
    expected_snapshots = [{k: ref[k] for k in ('localReferenceId', 'requestedUrl', 'bytes', 'sha256', 'editionObserved', 'sectionsRead')}
                          for ref in followup['references']]
    same('referenceSnapshots', concept['supplementalDefinitionEvidence']['referenceIdentitySnapshots'], expected_snapshots)
    same('positiveDefinitionBases', concept['definitionBasisIds'], ['B18'])
    historical_c12 = next(c for c in history['conceptCandidates'] if c['candidateId'] == 'C12')
    old_mappings = {m['mappingCandidateId']: m for m in history['mappingCandidates']}
    definition_round = current['definitionRevisionRounds'][0]
    body_round = current['sourceBodyRecomparisonRounds'][-1]
    same('definitionRound', definition_round['reviewRoundId'], DEFINITION_ROUND)
    same('previousConcept', definition_round['previousConceptSnapshot'], historical_c12)
    same('previousMappings', definition_round['previousMappingSnapshots'], [old_mappings[mid] for mid in sorted(TARGETS)])
    same('previousB10', definition_round['previousB10UnresolvedItem'], next(r for r in history['unresolvedItems'] if r['itemRef'] == 'B10'))
    same('bodyRound', body_round['reviewRoundId'], BODY_ROUND)
    same('priorDefinitionRound', body_round['previousDefinitionRevisionRoundRef'], DEFINITION_ROUND)
    same('previousBodyRound', current['sourceBodyRecomparisonRounds'][:-1], history['sourceBodyRecomparisonRounds'])
    same('previousInspectionSummary', body_round['previousInspectionSummary'], history['currentInspectionSummary'])
    records = {r['mappingCandidateRef']: r for r in body_round['records']}
    same('recordIds', sorted(records), sorted(TARGETS))
    sources = {s['sourceId']: s for s in history['officialSources']}
    for mid, record in records.items():
        old = old_mappings[mid]
        current_row = mappings[mid]
        same(mid + '.nonAssessmentFields', {k: v for k, v in current_row.items() if k != 'revisionAssessment'},
             {k: v for k, v in old.items() if k != 'revisionAssessment'})
        for key, old_key in (('sourceId', 'sourceId'), ('sourceLocatorFromBaseline', 'sourceLocator'),
            ('sourceSha256FromBaseline', 'sourceSha256FromBaseline'), ('effectiveStartInclusive', 'effectiveStartInclusive'),
            ('effectiveEndInclusive', 'effectiveEndInclusive')):
            same(mid + '.' + key, record[key], old[old_key])
        same(mid + '.definitionSnapshot', [record['candidateRef'], record['candidateDefinitionRevision'], record['candidateDefinitionText']],
             ['C12', 'draft-2', concept['definitionKo']])
        same(mid + '.observedLabel', record['observedLeafRaw'], old['sourceLocator']['leafRaw'])
        origin = record['sourceEvidenceOrigin']
        same(mid + '.viewer', [origin['url'], origin['viewerPage1Based']],
             [sources[old['sourceId']]['url'], old['sourceLocator']['pdfPhysicalPages'][0]])
        same(mid + '.evidence', record['technicalEvidenceSupplementRef'], concept['supplementalDefinitionEvidence'])
        annotation = current_row['revisionAssessment']
        same(mid + '.pointer', annotation['latestSourceBodyComparisonRef'], {'reviewRoundId': BODY_ROUND, 'mappingCandidateRef': mid})
        same(mid + '.currentVsOldKinds', [record['recommendedMatchKind'], record['historicalDraft1RecommendedMatchKind']],
             ['UNRESOLVED', old['revisionAssessment']['baselineRecommendedMatchKind']])
        same(mid + '.completedVsResolved', [annotation['sourceBodyRecomparisonCompleted'], annotation['revisedScopeComparisonCompleted'],
             annotation['currentRecommendedMatchKind'], annotation['canonicalMappingCreated']], [True, True, 'UNRESOLVED', False])

    # Derive counts from distinct mapping IDs and source/page pairs, not identity pages.
    all_records = [r for round_ in current['sourceBodyRecomparisonRounds'] for r in round_['records']]
    all_ids = [r['mappingCandidateRef'] for r in all_records]
    if len(all_ids) != len(set(all_ids)):
        errors.append('C12_CUMULATIVE_MAPPING_DUPLICATE')
    page_pairs = {(r['sourceId'], r['sourceEvidenceOrigin']['viewerPage1Based']) for r in all_records}
    summary = current['currentInspectionSummary']
    for key, value in {
        'officialViewerBodyReadMappings': len(set(all_ids)), 'officialViewerPagesInspected': len(page_pairs),
        'pendingSemanticResolutionsInInspectedMappings': sum(r['recommendedMatchKind'] == 'UNRESOLVED' for r in all_records),
        'partialScopeEditorialRecommendationsInInspectedMappings': sum(r['recommendedMatchKind'] == 'OVERLAPPING_SCOPE' for r in all_records),
        'latestRoundMappingCount': len(records),
        'latestRoundTargetPageCount': len({(r['sourceId'], r['sourceEvidenceOrigin']['viewerPage1Based']) for r in records.values()}),
    }.items():
        same('summary.' + key, summary[key], value)
    return sorted(set(errors))


def validate_c12_current(source_root: Path) -> list[str]:
    errors = validate_current_context(source_root)  # Actual core/worksheet/C11 bytes and historical gates.
    supplement_path = source_root / DEFAULT_SUPPLEMENT.relative_to(ROOT)
    revision_path = source_root / DEFAULT_RECOMPARISON.relative_to(ROOT)
    contract = load_json(CONTRACT_PATH)
    if git_blob_sha(supplement_path.read_bytes()) != contract['supplementBlobSha']:
        errors.append('C12_CURRENT_SUPPLEMENT_BYTES_CHANGED')
    if git_blob_sha(revision_path.read_bytes()) != contract['revisionBlobSha']:
        errors.append('C12_CURRENT_REVISION_BYTES_CHANGED')
    errors.extend(c12_context_errors(load_json(revision_path), load_json(supplement_path)))
    return sorted(set(errors))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source_root', type=Path)
    args = parser.parse_args(argv)
    try:
        errors = validate_c12_current(args.source_root)
    except (OSError, ValueError, RecursionError) as exc:
        print(f'QNET_C12_CURRENT_CONTEXT_INVALID_INPUT: {exc}', file=sys.stderr)
        return 2
    if errors:
        print('\n'.join(errors), file=sys.stderr)
        return 1
    print('QNET_C12_CURRENT_CONTEXT_VALID: definition=draft-2 mappings=M12/M22 unresolved=2; cumulativeMappings=12 sourcePages=11; '
          'wholeRevisionValidated=false; sourcesReacquired=false; approvals=0; publication=HOLD')
    for label, path in (('c12', DEFAULT_SUPPLEMENT), ('revision', DEFAULT_RECOMPARISON)):
        print(label + 'Blob=' + git_blob_sha((args.source_root / path.relative_to(ROOT)).read_bytes()))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
