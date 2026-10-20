"""Validate AI-delegated recommendations separately from personal/canonical approval."""
from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

try:
    from .qnet_review_validation import CONTRACT_PATH, TEXT, NULL, array, const, obj, load_json, schema_errors, _digest
    from .qnet_worksheet_validation import DEFAULT_INPUT, DEFAULT_SUPPLEMENT, validate_worksheet, worksheet_schema
except ImportError:
    from qnet_review_validation import CONTRACT_PATH, TEXT, NULL, array, const, obj, load_json, schema_errors, _digest
    from qnet_worksheet_validation import DEFAULT_INPUT, DEFAULT_SUPPLEMENT, validate_worksheet, worksheet_schema

FIELDS = ('conceptReviewItems', 'mappingReviewItems', 'relationReviewItems', 'boundaryReviewItems', 'rightsReviewItems')
EXTRA_ROOT = ('editorialPreparations', 'reviewAssignment', 'delegatedAssessmentSummary')


def pending_view(data: Any) -> Any:
    """Project known editorial extensions only; caller must validate their full schema first."""
    result = copy.deepcopy(data)
    if not isinstance(result, dict):
        return result
    for key in EXTRA_ROOT:
        result.pop(key, None)
    for field in FIELDS:
        for row in result.get(field, []):
            row.pop('delegatedAssessment', None)
            row.pop('editorialPreparationRef', None)
    return result


def delegated_schema(contract: dict, blank: dict) -> dict:
    spec = worksheet_schema(blank)
    strings = array(TEXT)
    identity = {
        'namedReviewer': const(contract['namedReviewer']), 'judgmentAuthor': const('Codex AI'),
        'method': const('AI_DELEGATED_BY_NAMED_REVIEWER'), 'recordedOn': const(contract['recordedOn']),
        'rationale': TEXT, 'status': const('DELEGATED_ASSESSMENT_RECORDED'),
        'isHumanPersonalAttestation': const(False), 'isCanonicalApproval': const(False),
    }
    basis_ref = obj({'basisId': TEXT})
    evidence_ref = obj({}, {k: TEXT for k in ('basisId', 'relationCandidateRef', 'editorialPreparationRef')})
    concepts = obj({**identity,
        'assessmentDecision': {'type': 'string', 'enum': blank['decisionVocabulary']['concept']},
        'evidenceReferences': array(basis_ref, 1), 'currentCanonicalState': const('PROPOSED'),
        'canonicalIdAllocated': const(False),
    }, {'recommendedDefinitionText': TEXT, 'recommendedLabelKo': TEXT})
    mappings = obj({**identity,
        'assessmentDecision': {'type': 'string', 'enum': blank['decisionVocabulary']['mapping']},
        'evidenceReferences': array(obj({'mappingCandidateRef': TEXT, 'sourceId': TEXT,
                                       'pinpointOrigin': const('BASELINE_LOCATOR')}), 1),
        'recommendedMatchKind': {'type': 'string', 'enum': blank['decisionVocabulary']['matchKind']},
        'epistemicKind': const('EDITORIAL_INTERPRETATION'),
        'scopeComparison': obj({key: {'type': ['string', 'null']} for key in ('overlap', 'sourceOnly', 'conceptOnly', 'unresolved')}),
        'mappingStagePreserved': const('PROPOSED'), 'currentMatchKindPreserved': const('UNRESOLVED'),
        'canonicalIdAllocated': const(False),
    })
    relations = obj({**identity,
        'assessmentDecision': {'type': 'string', 'enum': blank['decisionVocabulary']['relation']},
        'evidenceReferences': array(evidence_ref, 1),
        'recommendedRelationType': {'type': 'string', 'enum': ['broader', 'related']},
        'currentCanonicalState': const('PROPOSED'), 'structuralDirectionFinding': TEXT,
        'structuralCycleFinding': const('NO_CYCLE_IN_CURRENT_FIVE_CANDIDATE_RELATIONS'),
        'isIdentityAssertion': const(False),
    })
    boundaries = obj({**identity,
        'assessmentDecision': {'type': 'string', 'enum': blank['decisionVocabulary']['boundary']},
        'evidenceReferences': array(evidence_ref, 1), 'recommendedOptionRefs': strings,
        'canonicalAdoption': const(False),
    }, {'editorialDirection': const('PROCEED_WITH_SPLIT_DRAFT'),
        'optionsForFurtherDrafting': strings, 'deferredOptionRefs': strings})
    rights = obj({**identity,
        'assessmentDecision': const('UNKNOWN'),
        'evidenceReferences': array(obj({'rightsSubjectRef': TEXT, 'url': TEXT}), 1),
        'recommendedPublicationDecision': const('HOLD'), 'permissionGranted': const(False),
        'legalBasisAssessmentPerformed': const(False),
    })
    for field, child in zip(FIELDS, (concepts, mappings, relations, boundaries, rights)):
        row = spec['properties'][field]['items']
        row['required'].append('delegatedAssessment')
        row['properties']['delegatedAssessment'] = child
        # Only three recorded preparation bindings are permitted, checked semantically.
        if field in ('conceptReviewItems', 'mappingReviewItems', 'boundaryReviewItems'):
            row['properties']['editorialPreparationRef'] = TEXT
    spec['required'].extend(EXTRA_ROOT)
    spec['properties'].update({
        'editorialPreparations': array({'type': 'object'}, 1),
        'reviewAssignment': obj({
            'assignedReviewerName': const(contract['namedReviewer']), 'nameBasis': const('USER_SELF_DECLARATION'),
            'judgmentAuthor': const('Codex AI'), 'judgmentMethod': const('AI_DELEGATED_BY_NAMED_REVIEWER'),
            'delegationInstructionVerbatim': const(contract['delegationInstruction']),
            'recordedOn': const(contract['recordedOn']), 'scope': TEXT,
            'personalHumanAttestation': const('NOT_ATTESTED'), 'note': TEXT,
        }),
        'delegatedAssessmentSummary': obj({
            'namedReviewer': const(contract['namedReviewer']), 'judgmentAuthor': const('Codex AI'),
            'method': const('AI_DELEGATED_BY_NAMED_REVIEWER'),
            'completedMeaningAssessments': const(62), 'completedRightsAssessments': const(20),
            **{key: const(0) for key in ('completedPersonalHumanAttestations', 'canonicalApprovals',
                                       'mappingPromotions', 'reuseAuthorizations')},
            'publicationDecision': const('HOLD'), 'distinction': TEXT,
        }),
    })
    return spec


def validate_delegated(data: Any, core_path: Path = DEFAULT_INPUT,
                       supplement_path: Path = DEFAULT_SUPPLEMENT) -> list[str]:
    contracts = load_json(CONTRACT_PATH)
    contract, blank = contracts['delegatedWorksheet'], contracts['emptyWorksheet']
    errors = schema_errors(data, delegated_schema(contract, blank))
    if errors:
        return sorted(set(errors))
    # Validate annotations before projection; unknown fields and direct human claims survive no bypass.
    errors = validate_worksheet(pending_view(data), core_path, supplement_path)
    if errors:
        return ['DELEGATED_PENDING_BOUNDARY_INVALID'] + errors
    core, supplement = load_json(core_path), load_json(supplement_path)
    bases = {b['basisId'] for b in core['technicalDefinitionReferences']}
    bases.add(supplement['technicalReference']['supplementLocalReferenceId'])
    preps = data['editorialPreparations']
    prep_ids = [p.get('preparationId') for p in preps]
    if len(prep_ids) != len(contract['editorialPreparationFingerprints']) or set(map(str, prep_ids)) != set(contract['editorialPreparationFingerprints']):
        errors.append('DELEGATED_PREPARATION_IDS_CHANGED')
    for p in preps:
        pid = p.get('preparationId')
        if not isinstance(pid, str) or _digest(p) != contract['editorialPreparationFingerprints'].get(pid):
            errors.append('DELEGATED_EDITORIAL_PREPARATION_CHANGED')
    seen_bindings = {}
    for field in FIELDS:
        for row in data[field]:
            wid, a = row['worksheetItemId'], row['delegatedAssessment']
            if 'editorialPreparationRef' in row:
                seen_bindings[wid] = row['editorialPreparationRef']
            expected_prep = contract['preparationBindings'].get(wid)
            for ref in a['evidenceReferences']:
                keys = set(ref)
                valid = False
                if keys == {'basisId'} and field in ('conceptReviewItems', 'relationReviewItems', 'boundaryReviewItems'):
                    valid = ref['basisId'] in bases
                elif keys == {'mappingCandidateRef', 'sourceId', 'pinpointOrigin'} and field == 'mappingReviewItems':
                    valid = ref['mappingCandidateRef'] == row['mappingCandidateRef'] and ref['sourceId'] == row['sourceId']
                elif keys == {'relationCandidateRef'} and field == 'relationReviewItems':
                    valid = ref['relationCandidateRef'] == row['relationCandidateRef']
                elif keys == {'editorialPreparationRef'} and field == 'boundaryReviewItems':
                    valid = ref['editorialPreparationRef'] == expected_prep
                elif keys == {'rightsSubjectRef', 'url'} and field == 'rightsReviewItems':
                    valid = ref['rightsSubjectRef'] == row['rightsSubjectRef'] and ref['url'] == row['sourceUrl']
                if not valid:
                    errors.append(wid + ':DELEGATED_EVIDENCE_REFERENCE_INVALID')
            if field == 'mappingReviewItems':
                kind, decision = a['recommendedMatchKind'], a['assessmentDecision']
                if ((decision == 'RECOMMEND_MAPPING') == (kind == 'UNRESOLVED')):
                    errors.append(wid + ':DELEGATED_MAPPING_RECOMMENDATION_INCONSISTENT')
            elif field == 'relationReviewItems':
                expected_direction = 'SPECIFIC_TO_GENERAL' if row['proposedRelationTypeFromBaseline'] == 'broader' else 'SYMMETRIC_RELATED_SINGLE_PAIR'
                if a['recommendedRelationType'] != row['proposedRelationTypeFromBaseline'] or a['structuralDirectionFinding'] != expected_direction:
                    errors.append(wid + ':DELEGATED_RELATION_CONTRACT_CHANGED')
            elif field == 'boundaryReviewItems':
                options = set(row['optionRefs'])
                recommended, deferred = set(a['recommendedOptionRefs']), set(a.get('deferredOptionRefs', []))
                if not set(a.get('optionsForFurtherDrafting', [])).issubset(options) or not recommended.issubset(options) or not deferred.issubset(options) or recommended & deferred:
                    errors.append(wid + ':DELEGATED_OPTION_REFERENCE_INVALID')
                if (a['assessmentDecision'] == 'RECOMMEND_OPTION') != bool(recommended):
                    errors.append(wid + ':DELEGATED_OPTION_DECISION_INCONSISTENT')
    if seen_bindings != contract['preparationBindings']:
        errors.append('DELEGATED_PREPARATION_BINDINGS_CHANGED')
    return sorted(set(errors))
