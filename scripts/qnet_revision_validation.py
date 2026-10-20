"""Revision-2 review-only checks; the original 16-candidate bundle remains independent."""
from __future__ import annotations

import argparse
import copy
import hashlib
import sys
from pathlib import Path
from typing import Any

try:
    from .qnet_review_validation import (
        ROOT, CONTRACT_PATH, DEFAULT_INPUT, TEXT, NULL, RIGHTS, array, const, obj,
        load_json, parse_json, review_schema, schema_errors, identifier_errors, _digest,
    )
    from .qnet_supplement_validation import DEFAULT_SUPPLEMENT
    from .qnet_worksheet_validation import DEFAULT_WORKSHEET, worksheet_schema
    from .qnet_delegated_validation import validate_delegated
except ImportError:
    from qnet_review_validation import (
        ROOT, CONTRACT_PATH, DEFAULT_INPUT, TEXT, NULL, RIGHTS, array, const, obj,
        load_json, parse_json, review_schema, schema_errors, identifier_errors, _digest,
    )
    from qnet_supplement_validation import DEFAULT_SUPPLEMENT
    from qnet_worksheet_validation import DEFAULT_WORKSHEET, worksheet_schema
    from qnet_delegated_validation import validate_delegated

DEFAULT_REVISION = ROOT / 'ontology/QNET_INFO_PROCESS_ENGINEER_REVISED_DRAFTS_20261020.json'


def revision_schema(contracts: dict) -> dict:
    contract, assignment = contracts['revision2'], contracts['delegatedWorksheet']
    core = review_schema()['properties']
    identity = {
        'namedReviewer': const(assignment['namedReviewer']), 'judgmentAuthor': const('Codex AI'),
        'method': const('AI_DELEGATED_BY_NAMED_REVIEWER'), 'recordedOn': const(assignment['recordedOn']),
        'isHumanPersonalAttestation': const(False), 'isCanonicalApproval': const(False),
        'editorialDisposition': TEXT, 'rationale': TEXT,
    }
    prior = {'revisionProvenance': {'type': 'object'}}  # Exact type-sensitive baseline comparison below.
    def extend(spec: dict, fields: dict) -> dict:
        spec = copy.deepcopy(spec)
        spec['properties'].update(fields); spec['required'].extend(fields)
        return spec
    concept = extend(core['conceptCandidates']['items'], {
        **prior, 'revisionAssessment': obj({**identity, 'furtherReviewRequired': const(True)}),
    })
    concept['properties']['definitionEvidenceLimits'] = TEXT
    mapping = extend(core['mappingCandidates']['items'], {
        **prior, 'effectiveStartInclusive': TEXT, 'effectiveEndInclusive': TEXT, 'sourceSha256FromBaseline': TEXT,
        'revisionAssessment': obj({**identity, 'baselineRecommendedMatchKind': TEXT,
                                   'revisedScopeComparisonCompleted': const(False), 'canonicalMappingCreated': const(False)}),
    })
    relation = extend(core['conceptRelationCandidates']['items'], {
        **prior, **RIGHTS, 'revisionAssessment': obj(identity),
    })
    return obj({
        'format': const('REVIEW_ONLY_REVISED_CONCEPT_DRAFTS'), 'formatRevision': const(1),
        'bundleRevision': const('revision-2'), 'createdOn': const(contract['createdOn']),
        'timeZone': const('Asia/Seoul'), 'authoringMethod': const('AI_DELEGATED_EDITORIAL_REVISION'),
        'reviewAssignment': {'type': 'object'}, 'baseline': obj({k: const(v)for k,v in contract['baseline'].items()}),
        'notes': array(TEXT, 1), 'officialSources': core['officialSources'],
        'technicalDefinitionReferences': array({'type': 'object'}, 18),
        'conceptCandidates': array(concept, 17), 'mappingCandidates': array(mapping, 38),
        'conceptRelationCandidates': array(relation, 5),
        'revisionChanges': array(obj({'changeId': TEXT, 'baselineCandidateRefs': array(TEXT, 1),
                                     'revisedCandidateRefs': array(TEXT, 1), 'change': TEXT,
                                     'mappingCandidateRefs': array(TEXT), 'canonicalAdoption': const(False)}), 5),
        'unresolvedItems': array(obj({'itemRef': TEXT, 'status': TEXT, 'reason': TEXT}), 10),
        'rightsReviewItems': array({'type': 'object'}, 20),
        **{key: const(0)for key in ('canonicalWrites','officialMappingsCreated','mappingPromotions',
                                  'personalHumanAttestations','canonicalApprovals')}, **RIGHTS,
        'publicationBoundary': worksheet_schema(contracts['emptyWorksheet'])['properties']['publicationBoundary'],
        'boundaryProposalDisposition': array({'type': 'object'}, 3),
        'derivedEditorialContentRightsReview': obj({**RIGHTS, 'intendedUse': TEXT, 'permissionEvidence': NULL,
                                                   'rightsReviewer': NULL, 'decision': NULL, 'note': TEXT}),
        'editorialPreparationsFromBaseline': array({'type': 'object'}, 1),
        'validationSnapshot': obj({'checkedOn': const(contract['createdOn']),
                                  'method': const('PROGRAMMATIC_STRUCTURAL_AND_BASELINE_COMPARISON'),
                                  'checksPassed': const(27), 'checks': array(TEXT, 27), 'scopeLimit': TEXT}),
    })


def validate_revision(data: Any, core_path: Path = DEFAULT_INPUT,
                      worksheet_path: Path = DEFAULT_WORKSHEET,
                      supplement_path: Path = DEFAULT_SUPPLEMENT) -> list[str]:
    contracts = load_json(CONTRACT_PATH); contract = contracts['revision2']
    errors = schema_errors(data, revision_schema(contracts))
    if errors:
        return sorted(set(errors))
    snapshots = {}
    for label, path, sha_key in (('core',core_path,'coreBundleBlobSha'),
                                 ('worksheet',worksheet_path,'worksheetBlobSha'),
                                 ('supplement',supplement_path,'supplementBlobSha')):
        raw = path.read_bytes()
        sha = hashlib.sha1(b'blob '+str(len(raw)).encode('ascii')+b'\0'+raw).hexdigest()
        if sha != contract['baseline'][sha_key]:
            errors.append(label + ':REVISION_BASELINE_BYTES_CHANGED')
        snapshots[label] = parse_json(raw.decode('utf-8'))
    source_errors = validate_delegated(snapshots['worksheet'], core_path, supplement_path)
    if errors or source_errors:
        return sorted(set(errors + ['REVISION_SOURCE_INVALID'] + source_errors))
    core, worksheet, supplement = (snapshots[k]for k in ('core','worksheet','supplement'))

    def expect(path: str, observed: Any, expected: Any) -> None:
        if _digest(observed) != _digest(expected):
            errors.append(path + ':REVISION_BASELINE_MISMATCH')

    def index(rows: list[dict], key: str, expected: list | dict, prefix: str) -> dict:
        ids = [r.get(key) for r in rows]
        errors.extend(identifier_errors(ids, prefix, 'REVISION_RECORD'))
        if len(ids) != len(expected) or set(map(str, ids)) != set(expected):
            errors.append(key + ':REVISION_ID_SET_CHANGED')
        return {r[key]: r for r in rows if isinstance(r.get(key), str)}

    base_c = {r['candidateId']:r for r in core['conceptCandidates']}
    base_m = {r['mappingCandidateId']:r for r in core['mappingCandidates']}
    base_r = {r['relationCandidateId']:r for r in core['conceptRelationCandidates']}
    sources = {r['sourceId']:r for r in core['officialSources']}
    w_c = {r['candidateRef']:r for r in worksheet['conceptReviewItems']}
    w_m = {r['mappingCandidateRef']:r for r in worksheet['mappingReviewItems']}
    w_r = {r['relationCandidateRef']:r for r in worksheet['relationReviewItems']}
    w_b = {r['boundaryProposalRef']:r for r in worksheet['boundaryReviewItems']}
    assignment = copy.deepcopy(worksheet['reviewAssignment'])
    assignment['baselineAssessmentScope'] = assignment['scope']
    assignment['scope'] = data['reviewAssignment'].get('scope')
    if not isinstance(assignment['scope'], str) or not assignment['scope'].strip():
        errors.append('REVISION_ASSIGNMENT_SCOPE_REQUIRED')
    expect('reviewAssignment', data['reviewAssignment'], assignment)
    revised_sources = index(data['officialSources'],'sourceId',sources,'qnet-')
    for sid, source in revised_sources.items():
        expect(sid,source,sources.get(sid))
    bases = index(data['technicalDefinitionReferences'],'basisId',[f'B{i:02}'for i in range(1,19)],'B')
    for original in core['technicalDefinitionReferences']:
        expect(original['basisId'],bases.get(original['basisId']),original)
    t = supplement['technicalReference']
    expected_b18 = {key:t[key]for key in ('title','requestedUrl','inspectionStatus','rightsStatus','publicationDecision',
                                         'sourceRole','packageName','packageVersionDisplayed','distributionSeries','acquisitionMode','fileSha256')}
    expected_b18.update(basisId='B18',url=t['resolvedUrl'],pinpoint='; '.join(t['sectionsRead']),
                        scopeLimit=' '.join(t['limits']),checkedOn=supplement['checkedOn'],provenance={
                            'supplementPath':contract['baseline']['supplementPath'],
                            'supplementBlobSha':contract['baseline']['supplementBlobSha'],
                            'technicalReferenceOriginal':t,'rightsReviewOriginal':supplement['rightsReview'],
                            'retrievalHistory':supplement['retrievalHistory']})
    expect('B18',bases.get('B18'),expected_b18)
    concepts = index(data['conceptCandidates'],'candidateId',contract['conceptIds'],'C')
    if {cid for cid,c in concepts.items()if 'definitionEvidenceLimits'in c} != set(contract['evidenceLimitCandidates']):
        errors.append('REVISION_EVIDENCE_LIMIT_RECORDS_CHANGED')
    changed_targets = set()
    for cid, candidate in concepts.items():
        pinned = contract['conceptProvenance'].get(cid)
        if not pinned:
            continue
        old_id = pinned['baselineCandidateRef']
        provenance = {**pinned,'priorDelegatedAssessment':w_c[old_id]['delegatedAssessment']}
        expect(cid+'.provenance',candidate['revisionProvenance'],provenance)
        expect(cid+'.labels',[candidate['proposedLabelKo'],candidate['proposedLabelEn']],contract['conceptLabels'][cid])
        expect(cid+'.disposition',candidate['revisionAssessment']['editorialDisposition'],contract['conceptDispositions'][cid])
        if any(ref not in bases for ref in candidate['definitionBasisIds']):
            errors.append(cid+':REVISION_DANGLING_BASIS_REFERENCE')
        kind = pinned['changeKind']
        if kind in ('REVISED_IN_REVIEW_DRAFT_ONLY','SPLIT_IN_REVIEW_DRAFT_ONLY'):
            changed_targets.add(cid)
        if kind in ('CARRIED_FORWARD','SUPPLEMENT_REFERENCE_ADDED_DEFINITION_UNCHANGED'):
            for key,value in base_c[old_id].items():
                if kind.startswith('SUPPLEMENT') and key=='definitionBasisIds':
                    expect(cid+'.definitionBasisIds',sorted(candidate[key]),sorted(base_c[old_id][key]+['B18']))
                else:
                    expect(cid+'.'+key,candidate[key],value)
        if kind=='SPLIT_IN_REVIEW_DRAFT_ONLY':
            option = next(o for o in worksheet['editorialPreparations'][0]['preparedOptions'] if o['optionRef']==pinned['optionRef'])
            for key, source_key in (('proposedLabelKo','labelKo'),('proposedLabelEn','labelEn'),('definitionKo','definitionKo'),
                                    ('includedScope','includedScope'),('excludedScope','excludedScope'),('definitionBasisIds','basisIds')):
                expect(cid+'.'+key,candidate[key],option[source_key])
    mappings = index(data['mappingCandidates'],'mappingCandidateId',base_m,'M')
    recompare = set()
    for mid,row in mappings.items():
        original=base_m.get(mid)
        if not original: continue
        target='C09-B' if mid=='M09' else original['candidateConceptRef']
        expect(mid+'.target',row['candidateConceptRef'],target)
        if row['candidateConceptRef'] not in concepts:
            errors.append(mid+':REVISION_DANGLING_CONCEPT_REFERENCE')
        for key in ('sourceId','sourceLocator'):
            expect(mid+'.'+key,row[key],original[key])
        source=sources[original['sourceId']]
        for key,source_key in (('effectiveStartInclusive','effectiveStartInclusive'),('effectiveEndInclusive','effectiveEndInclusive'),('sourceSha256FromBaseline','sha256')):
            expect(mid+'.'+key,row[key],source[source_key])
        changed=target in changed_targets
        if changed: recompare.add(mid)
        provenance={'baselineMappingCandidateRef':mid,'baselineCandidateConceptRef':original['candidateConceptRef'],
                    'baselineWorksheetItemId':'MR-'+mid,'priorDelegatedAssessment':w_m[mid]['delegatedAssessment'],
                    'priorAssessmentAppliesTo':'BASELINE_CONCEPT_DEFINITION',
                    'changeKind':'DRAFT_TARGET_REDIRECT_ONLY' if mid=='M09' else ('TARGET_DEFINITION_CHANGED_SOURCE_UNCHANGED' if changed else 'CARRIED_FORWARD')}
        if mid=='M09':provenance['editorialPreparationRef']='BR01-split-draft-2'
        expect(mid+'.provenance',row['revisionProvenance'],provenance)
        expect(mid+'.priorMatchKind',row['revisionAssessment']['baselineRecommendedMatchKind'],w_m[mid]['delegatedAssessment']['recommendedMatchKind'])
        disposition='RECOMPARISON_REQUIRED_AFTER_DRAFT_CHANGE' if changed else 'BASELINE_COMPARISON_CARRIED_AS_EDITORIAL_NOTE'
        expect(mid+'.disposition',row['revisionAssessment']['editorialDisposition'],disposition)
    if len(recompare)!=10:errors.append('REVISION_RECOMPARISON_COUNT_CHANGED')
    if any(m['candidateConceptRef']=='C09-A'for m in mappings.values()):errors.append('REVISION_C09A_OFFICIAL_MAPPING_FORBIDDEN')
    relations=index(data['conceptRelationCandidates'],'relationCandidateId',base_r,'R')
    for rid,row in relations.items():
        original=base_r.get(rid)
        if not original:continue
        for key,value in original.items():expect(rid+'.'+key,row[key],value)
        if row['sourceCandidateRef'] not in concepts or row['targetCandidateRef'] not in concepts:errors.append(rid+':REVISION_DANGLING_CONCEPT_REFERENCE')
        expect(rid+'.provenance',row['revisionProvenance'],{'baselineRelationCandidateRef':rid,'baselineWorksheetItemId':'ER-'+rid,'priorDelegatedAssessment':w_r[rid]['delegatedAssessment']})
        expect(rid+'.disposition',row['revisionAssessment']['editorialDisposition'],'DEFERRED_PENDING_C11_SCOPE_REVISION'if rid=='R04'else'BASELINE_RELATION_CARRIED_AS_EDITORIAL_NOTE')
    changes=index(data['revisionChanges'],'changeId',contract['changeBindings'],'V2-')
    for vid,row in changes.items():
        expect(vid,{k:row[k]for k in ('baselineCandidateRefs','revisedCandidateRefs','mappingCandidateRefs')},contract['changeBindings'].get(vid))
    unresolved=index(data['unresolvedItems'],'itemRef',contract['unresolvedStatuses'],'')
    for iid,row in unresolved.items():expect(iid+'.status',row['status'],contract['unresolvedStatuses'].get(iid))
    rights=index(data['rightsReviewItems'],'worksheetItemId',{r['worksheetItemId']:r for r in worksheet['rightsReviewItems']},'WR')
    for row in worksheet['rightsReviewItems']:expect(row['worksheetItemId'],rights.get(row['worksheetItemId']),row)
    boundaries=index(data['boundaryProposalDisposition'],'boundaryProposalRef',w_b,'BR')
    for bid,row in boundaries.items():
        if bid not in w_b:continue
        expected={'worksheetItemId':'BRW-'+bid,'boundaryProposalRef':bid,'priorDelegatedAssessment':w_b[bid]['delegatedAssessment'],
                  'canonicalAdoption':False,'proposalSource':{'path':contract['baseline']['coreBundlePath'],'blobSha':contract['baseline']['coreBundleBlobSha'],
                  'reviewRoundId':core['editorialReviewRounds'][0]['reviewRoundId'],'proposalId':bid}}
        expect(bid+'.disposition',row,expected)
    expect('editorialPreparationsFromBaseline',data['editorialPreparationsFromBaseline'],worksheet['editorialPreparations'])
    expect('validationSnapshot.checks',data['validationSnapshot']['checks'],contract['validationChecks'])
    return sorted(set(errors))


def main(argv: list[str]|None=None)->int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path',nargs='?',type=Path,default=DEFAULT_REVISION)
    parser.add_argument('--bundle',type=Path,default=DEFAULT_INPUT)
    parser.add_argument('--worksheet',type=Path,default=DEFAULT_WORKSHEET)
    parser.add_argument('--supplement',type=Path,default=DEFAULT_SUPPLEMENT)
    parser.add_argument('--mode',choices=('initial','current'),default='current',
                        help='Current includes both reinspection rounds; initial rejects those extensions.')
    args=parser.parse_args(argv)
    try:
        data=load_json(args.path)
        if args.mode=='current':
            try:
                from .qnet_recomparison_validation import validate_recomparison
            except ImportError:
                from qnet_recomparison_validation import validate_recomparison
            errors=validate_recomparison(data,core_path=args.bundle,worksheet_path=args.worksheet,supplement_path=args.supplement)
        else:
            errors=validate_revision(data,args.bundle,args.worksheet,args.supplement)
    except (OSError,ValueError,RecursionError)as exc:
        print(f'QNET_REVISION_INVALID_INPUT: {exc}',file=sys.stderr);return 2
    if errors:print('\n'.join(errors),file=sys.stderr);return 1
    print('QNET_REVISION_VALID: concepts=17 mappings=38 relations=5 references=18; originalConcepts=16; publication=HOLD; mode='+args.mode)
    return 0


if __name__=='__main__':raise SystemExit(main())
