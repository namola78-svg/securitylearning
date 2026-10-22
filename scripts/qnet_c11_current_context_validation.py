"""Check C11 bindings in a newer review checkout against preserved history.

Only the C11 context is compared. This does not validate an entire newer
revision, reacquire a PDF, authenticate a reviewer, or authorize reuse.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

try:
    from .qnet_review_validation import ROOT, DEFAULT_INPUT, load_json, _digest, git_blob_sha
    from .qnet_c11_validation import validate_c11 as validate_contract
    from .qnet_c11_recorded_evidence_validation import DEFAULT_C11, validate_c11 as validate_record
    from .qnet_recorded_snapshot_validation import DEFAULT_RECOMPARISON
    from .qnet_worksheet_validation import DEFAULT_WORKSHEET
except ImportError:
    from qnet_review_validation import ROOT, DEFAULT_INPUT, load_json, _digest, git_blob_sha
    from qnet_c11_validation import validate_c11 as validate_contract
    from qnet_c11_recorded_evidence_validation import DEFAULT_C11, validate_c11 as validate_record
    from qnet_recorded_snapshot_validation import DEFAULT_RECOMPARISON
    from qnet_worksheet_validation import DEFAULT_WORKSHEET


EVIDENCE_BLOB = '29fc2b0b867f5bf16f2a835497bb75c82de2d9b0'


def context_errors(current: object, historical: dict) -> list[str]:
    """Compare selected full records; unrelated definition rounds are out of scope."""
    if not isinstance(current, dict):
        return ['C11_CURRENT_REVISION_OBJECT_REQUIRED']
    errors = []

    def same(label, actual, expected):
        if _digest(actual) != _digest(expected):
            errors.append(label + ':C11_CURRENT_CONTEXT_CHANGED')

    # Whole records include provenance, human/AI separation and rights. These
    # are compared to independently validated history, never to input claims.
    for key in ('format', 'formatRevision', 'createdOn', 'timeZone', 'baseline',
                'authoringMethod', 'reviewAssignment',
                'officialSources', 'technicalDefinitionReferences', 'rightsReviewItems',
                'canonicalWrites', 'officialMappingsCreated', 'mappingPromotions',
                'personalHumanAttestations', 'canonicalApprovals', 'rightsStatus',
                'publicationDecision', 'publicationBoundary', 'derivedEditorialContentRightsReview'):
        same(key, current.get(key), historical[key])
    for key, id_key, targets in (
        ('conceptCandidates', 'candidateId', {'C11'}),
        ('mappingCandidates', 'mappingCandidateId', {'M11', 'M21'}),
        ('conceptRelationCandidates', 'relationCandidateId', {'R04'}),
        ('boundaryProposalDisposition', 'boundaryProposalRef', {'BR02'}),
    ):
        rows = current.get(key)
        if not isinstance(rows, list) or any(
            not isinstance(row, dict) or not isinstance(row.get(id_key), str) for row in rows
        ):
            errors.append(key + ':C11_CURRENT_INVALID_RECORDS')
            continue
        ids = [row[id_key] for row in rows]
        if len(ids) != len(set(ids)):
            errors.append(key + ':C11_CURRENT_DUPLICATE_ID')
        indexed = {row[id_key]: row for row in rows}
        original = {row[id_key]: row for row in historical[key]}
        if set(indexed) != set(original):
            errors.append(key + ':C11_CURRENT_ID_SET_CHANGED')
        for identifier in sorted(targets):
            same(identifier, indexed.get(identifier), original[identifier])
    return sorted(set(errors))


def validate_current_context(source_root: Path) -> list[str]:
    c11_path = source_root / DEFAULT_C11.relative_to(ROOT)
    core_path = source_root / DEFAULT_INPUT.relative_to(ROOT)
    revision_path = source_root / DEFAULT_RECOMPARISON.relative_to(ROOT)
    worksheet_path = source_root / DEFAULT_WORKSHEET.relative_to(ROOT)
    # Historical baseline files are deliberately NOT replaced by the new
    # revision. Its C12 changes must not rewrite the C11 observation history.
    data = load_json(c11_path)
    errors = validate_contract(data) + validate_record(data)
    if errors:
        return sorted(set(errors))
    # Seal free text as well as approval flags: selected findings must not gain
    # whole-paper or permission claims while structured booleans remain false.
    if git_blob_sha(c11_path.read_bytes()) != EVIDENCE_BLOB:
        errors.append('C11_CURRENT_EVIDENCE_BYTES_CHANGED')
    if core_path.read_bytes() != DEFAULT_INPUT.read_bytes():
        errors.append('C11_CURRENT_CORE_BYTES_CHANGED')
    if worksheet_path.read_bytes() != DEFAULT_WORKSHEET.read_bytes():
        errors.append('C11_CURRENT_WORKSHEET_BYTES_CHANGED')
    errors.extend(context_errors(load_json(revision_path), load_json(DEFAULT_RECOMPARISON)))
    return sorted(set(errors))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source_root', nargs='?', type=Path, default=ROOT)
    args = parser.parse_args(argv)
    try:
        errors = validate_current_context(args.source_root)
        if errors:
            print('\n'.join(errors), file=sys.stderr)
            return 1
        paths = (DEFAULT_C11, DEFAULT_INPUT, DEFAULT_RECOMPARISON, DEFAULT_WORKSHEET)
        blobs = [git_blob_sha((args.source_root / p.relative_to(ROOT)).read_bytes()) for p in paths]
    except (OSError, ValueError, RecursionError) as exc:
        print(f'QNET_C11_CURRENT_CONTEXT_INVALID_INPUT: {exc}', file=sys.stderr)
        return 2
    print('QNET_C11_CURRENT_CONTEXT_VALID: references=4 rights=4; C11/BR02/R04/M11/M21 preserved; '
          'wholeRevisionValidated=false; pdfRehashed=false; humanApprovals=0; publication=HOLD')
    print('inputBlobs(c11,core,revision,worksheet)=' + ','.join(blobs))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
