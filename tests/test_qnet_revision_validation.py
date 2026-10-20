"""Revision-2 remains distinct from the original 16-candidate review bundle."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from qnet_review_validation import DEFAULT_INPUT, load_json
from qnet_revision_validation import DEFAULT_REVISION, validate_revision
from qnet_recomparison_validation import initial_view


class QnetRevisionTests(unittest.TestCase):
    def setUp(self):
        self.original=initial_view(load_json(DEFAULT_REVISION))
        self.data=copy.deepcopy(self.original)

    def deny(self,fragment=None,**paths):
        errors=validate_revision(self.data,**paths)
        self.assertTrue(errors,'Invalid revision passed')
        if fragment:self.assertTrue(any(fragment in e for e in errors),errors)

    def test_actual_revision_passes_and_original_16_candidates_remain_unchanged(self):
        before=DEFAULT_INPUT.read_bytes(),DEFAULT_REVISION.read_bytes()
        self.assertEqual(validate_revision(self.data),[])
        self.assertEqual(self.data,self.original)
        self.assertEqual(before,(DEFAULT_INPUT.read_bytes(),DEFAULT_REVISION.read_bytes()))
        core=load_json(DEFAULT_INPUT)
        self.assertEqual(len(core['conceptCandidates']),16)
        self.assertIn('C09',{c['candidateId']for c in core['conceptCandidates']})
        self.assertEqual(len(self.data['conceptCandidates']),17)

    def test_record_order_and_revised_editorial_prose_remain_editable(self):
        self.data['conceptCandidates'][2]['definitionKo']='수정된 개정 검토 정의.'
        for field in ('conceptCandidates','mappingCandidates','conceptRelationCandidates','technicalDefinitionReferences','rightsReviewItems'):
            self.data[field].reverse()
        self.assertEqual(validate_revision(self.data),[])

    def test_duplicate_missing_renamed_ids_fail_in_every_namespace(self):
        for field,key in (('conceptCandidates','candidateId'),('mappingCandidates','mappingCandidateId'),
                          ('conceptRelationCandidates','relationCandidateId'),('technicalDefinitionReferences','basisId'),
                          ('revisionChanges','changeId'),('unresolvedItems','itemRef'),('rightsReviewItems','worksheetItemId')):
            for change in ('duplicate','missing','renamed'):
                with self.subTest(field=field,change=change):
                    self.data=copy.deepcopy(self.original);rows=self.data[field]
                    if change=='duplicate':rows[1][key]=rows[0][key]
                    elif change=='missing':rows.pop()
                    else:rows[0][key]+='-new'
                    self.deny()

    def test_split_identity_cannot_restore_c09_or_exchange_children(self):
        for cid in ('C09-A','C09-B'):
            self.data=copy.deepcopy(self.original)
            next(c for c in self.data['conceptCandidates']if c['candidateId']==cid)['candidateId']='C09'
            self.deny('REVISION_ID_SET_CHANGED')
        self.data=copy.deepcopy(self.original)
        a,b=[c for c in self.data['conceptCandidates']if c['candidateId'].startswith('C09-')]
        a['definitionKo'],b['definitionKo']=b['definitionKo'],a['definitionKo']
        self.deny('REVISION_BASELINE_MISMATCH')

    def test_only_m09_can_retarget_and_c09a_cannot_acquire_mapping(self):
        for index,target in ((8,'C09-A'),(8,'C09'),(7,'C09-B'),(8,'C99')):
            with self.subTest(index=index,target=target):
                self.data=copy.deepcopy(self.original)
                self.data['mappingCandidates'][index]['candidateConceptRef']=target
                self.deny()

    def test_mapping_locator_date_hash_and_source_identity_are_preserved(self):
        for key,value in (('sourceId','qnet-info-process-engineer-2027-2029'),('effectiveStartInclusive','2025-01-01'),
                          ('effectiveEndInclusive','2027-01-01'),('sourceSha256FromBaseline','0'*64)):
            self.data=copy.deepcopy(self.original);self.data['mappingCandidates'][0][key]=value
            self.deny('REVISION_BASELINE_MISMATCH')
        self.data=copy.deepcopy(self.original)
        self.data['mappingCandidates'][19]['sourceLocator']['detailPrintedOrdinalRaw']='1.'
        self.deny('REVISION_BASELINE_MISMATCH')
        self.data=copy.deepcopy(self.original);self.data['officialSources'][0]['reportId']=1453
        self.deny('REVISION_BASELINE_MISMATCH')

    def test_exact_ten_recomparisons_cannot_be_downgraded_or_added(self):
        for index,replacement in ((2,'BASELINE_COMPARISON_CARRIED_AS_EDITORIAL_NOTE'),
                                  (0,'RECOMPARISON_REQUIRED_AFTER_DRAFT_CHANGE')):
            self.data=copy.deepcopy(self.original)
            self.data['mappingCandidates'][index]['revisionAssessment']['editorialDisposition']=replacement
            self.deny('REVISION_BASELINE_MISMATCH')
        self.data=copy.deepcopy(self.original)
        self.data['mappingCandidates'][8]['revisionAssessment']['revisedScopeComparisonCompleted']=True
        self.deny(':const')

    def test_carried_forward_definition_cannot_change_without_revision_contract(self):
        self.data['conceptCandidates'][1]['definitionKo']='승계 정의의 미신고 수정.'
        self.deny('REVISION_BASELINE_MISMATCH')
        self.data=copy.deepcopy(self.original)
        c12=next(c for c in self.data['conceptCandidates']if c['candidateId']=='C12')
        c12['definitionBasisIds']=['B18']
        self.deny('REVISION_BASELINE_MISMATCH')

    def test_baseline_bytes_and_claimed_commit_cannot_be_substituted(self):
        self.data['baseline']['commit']='0'*40
        self.deny(':const')
        self.data=copy.deepcopy(self.original)
        with tempfile.TemporaryDirectory()as d:
            path=Path(d)/'bundle.json';path.write_bytes(DEFAULT_INPUT.read_bytes()+b'\n')
            self.deny('REVISION_BASELINE_BYTES_CHANGED',core_path=path)

    def test_original_17_technical_objects_and_b18_provenance_are_preserved(self):
        self.data['technicalDefinitionReferences'][9]['inspectionStatus']='BODY_READ'
        self.deny('REVISION_BASELINE_MISMATCH')
        for change in ('version','hash','rights','history'):
            self.data=copy.deepcopy(self.original);b=self.data['technicalDefinitionReferences'][-1]
            if change=='version':b['packageVersionDisplayed']='latest'
            elif change=='hash':b['fileSha256']='0'*64
            elif change=='rights':b['provenance']['rightsReviewOriginal']['rightsStatus']='AUTHORIZED'
            else:b['provenance']['retrievalHistory']['earlierB10Status']='BODY_READ'
            self.deny('REVISION_BASELINE_MISMATCH')

    def test_dangling_definition_basis_and_prior_assessment_tampering_fail(self):
        self.data['conceptCandidates'][0]['definitionBasisIds']=['B99']
        self.deny('REVISION_DANGLING_BASIS_REFERENCE')
        for field in ('conceptCandidates','mappingCandidates','conceptRelationCandidates'):
            self.data=copy.deepcopy(self.original)
            self.data[field][0]['revisionProvenance']['priorDelegatedAssessment']['isCanonicalApproval']=True
            self.deny('REVISION_BASELINE_MISMATCH')
        self.data=copy.deepcopy(self.original)
        self.data['mappingCandidates'][3]['revisionAssessment']['baselineRecommendedMatchKind']='IDENTICAL_SCOPE'
        self.deny('REVISION_BASELINE_MISMATCH')

    def test_all_revision_annotations_cannot_claim_personal_or_canonical_approval(self):
        for field in ('conceptCandidates','mappingCandidates','conceptRelationCandidates'):
            for index in range(len(self.original[field])):
                for key in ('isHumanPersonalAttestation','isCanonicalApproval'):
                    self.data=copy.deepcopy(self.original)
                    self.data[field][index]['revisionAssessment'][key]=True
                    self.deny(':const')

    def test_expert_ids_mapping_creation_states_and_counters_remain_unapproved(self):
        for field in ('conceptCandidates','mappingCandidates','conceptRelationCandidates'):
            for key in ('expertReviewer','expertDecision'):
                self.data=copy.deepcopy(self.original);self.data[field][0][key]='claimed:human'
                self.deny(':type')
        for key in ('canonicalWrites','officialMappingsCreated','mappingPromotions','personalHumanAttestations','canonicalApprovals'):
            self.data=copy.deepcopy(self.original);self.data[key]=1;self.deny(':const')
        self.data=copy.deepcopy(self.original);self.data['mappingCandidates'][0]['matchKind']='OVERLAPPING_SCOPE';self.deny(':const')
        self.data=copy.deepcopy(self.original);self.data['mappingCandidates'][0]['revisionAssessment']['canonicalMappingCreated']=True;self.deny(':const')

    def test_r04_deferral_relation_direction_and_status_cannot_change(self):
        self.data['conceptRelationCandidates'][3]['revisionAssessment']['editorialDisposition']='BASELINE_RELATION_CARRIED_AS_EDITORIAL_NOTE'
        self.deny('REVISION_BASELINE_MISMATCH')
        self.data=copy.deepcopy(self.original);r=self.data['conceptRelationCandidates'][0]
        r['sourceCandidateRef'],r['targetCandidateRef']=r['targetCandidateRef'],r['sourceCandidateRef']
        self.deny('REVISION_BASELINE_MISMATCH')
        self.data=copy.deepcopy(self.original);self.data['unresolvedItems'][7]['status']='APPROVED'
        self.deny('REVISION_BASELINE_MISMATCH')

    def test_rights_20_and_derived_rights_do_not_gain_permissions(self):
        for change in ('status','permission','human'):
            self.data=copy.deepcopy(self.original);row=self.data['rightsReviewItems'][0]
            if change=='status':row['currentRightsStatus']='AUTHORIZED'
            elif change=='permission':row['allowedActions']['commercialUse']=True
            else:row['humanReview']['reviewerName']='이기영'
            self.deny('REVISION_BASELINE_MISMATCH')
        self.data=copy.deepcopy(self.original);self.data['derivedEditorialContentRightsReview']['permissionEvidence']='claimed:permission'
        self.deny(':type')
        self.data=copy.deepcopy(self.original);self.data['publicationBoundary']['publicReleaseRequested']=True;self.deny(':const')

    def test_change_links_boundary_adoption_and_preparation_are_preserved(self):
        self.data['revisionChanges'][2]['revisedCandidateRefs']=['C09-A']
        self.deny('REVISION_BASELINE_MISMATCH')
        self.data=copy.deepcopy(self.original);self.data['boundaryProposalDisposition'][0]['canonicalAdoption']=True
        self.deny('REVISION_BASELINE_MISMATCH')
        self.data=copy.deepcopy(self.original);self.data['boundaryProposalDisposition'][0]['boundaryProposalRef']='BR99'
        self.deny('REVISION_ID_SET_CHANGED')
        self.data=copy.deepcopy(self.original);self.data['editorialPreparationsFromBaseline'][0]['adopted']=True
        self.deny('REVISION_BASELINE_MISMATCH')

    def test_evidence_limit_records_and_validation_claims_cannot_disappear(self):
        self.data['conceptCandidates'][0].pop('definitionEvidenceLimits')
        self.deny('REVISION_EVIDENCE_LIMIT_RECORDS_CHANGED')
        self.data=copy.deepcopy(self.original);self.data['validationSnapshot']['checks'][0]='UNVERIFIED_NEW_CHECK'
        self.deny('REVISION_BASELINE_MISMATCH')

    def test_unknown_fields_and_malformed_nested_ids_fail_without_exception(self):
        self.data['humanApprovalId']='claimed:approval';self.deny(':additionalProperties')
        for field in ('technicalDefinitionReferences','rightsReviewItems','boundaryProposalDisposition'):
            self.data=copy.deepcopy(self.original)
            key={'technicalDefinitionReferences':'basisId','rightsReviewItems':'worksheetItemId','boundaryProposalDisposition':'boundaryProposalRef'}[field]
            self.data[field][0][key]=[]
            self.deny()
        for value in (None,[],0,'text'):self.assertTrue(validate_revision(value))

    def test_authorship_assignment_is_not_personal_attestation(self):
        self.data['reviewAssignment']['judgmentAuthor']='이기영'
        self.deny('REVISION_BASELINE_MISMATCH')
        self.data=copy.deepcopy(self.original);self.data['reviewAssignment']['personalHumanAttestation']='ATTESTED'
        self.deny('REVISION_BASELINE_MISMATCH')

    def test_cli_valid_invalid_malformed_and_missing_source(self):
        script=str(ROOT/'scripts/qnet_revision_validation.py')
        with tempfile.TemporaryDirectory()as d:
            p=Path(d)/'revision.json'
            for value,code in ((self.original,0),({**self.original,'canonicalWrites':1},1)):
                p.write_text(json.dumps(value),encoding='utf-8')
                r=subprocess.run([sys.executable,script,str(p),'--mode','initial'],cwd=d,capture_output=True,text=True)
                self.assertEqual(r.returncode,code,r.stderr)
            for raw in ('{broken','{"x":NaN}','{"x":0,"x":1}'):
                p.write_text(raw,encoding='utf-8');r=subprocess.run([sys.executable,script,str(p)],capture_output=True,text=True)
                self.assertEqual(r.returncode,2)
            p.write_text(json.dumps(self.original),encoding='utf-8')
            r=subprocess.run([sys.executable,script,str(p),'--mode','initial','--bundle',str(p)+'.missing'],capture_output=True,text=True)
            self.assertEqual(r.returncode,2);self.assertNotIn('Traceback',r.stderr)


if __name__=='__main__':unittest.main()
