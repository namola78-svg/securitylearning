"""Mutation tests for the isolated four-package review; no teaching code runs."""
import copy
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import four_package_ontology_review as review


class FourPackageReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        manifest = json.loads((ROOT / review.REVIEW / 'inputs.json').read_text())
        paths = [x['path'] for x in manifest['files']]
        paths += [str(p.relative_to(ROOT)) for p in (ROOT / review.REVIEW).glob('*.json')]
        paths += [str(review.REVIEW / 'handoff.ko.md')]
        for name in paths:
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)

    def change(self, name, mutate):
        path = self.root / name
        data = json.loads(path.read_text())
        mutate(data)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')

    def semantic(self, mutate, code):
        self.change(review.REVIEW / 'semantic-review.json', mutate)
        with self.assertRaisesRegex(ValueError, code):
            review.run(self.root)

    def package(self, mutate, code, seen=None):
        name = next(iter(review.PACKAGES))
        data = json.loads((self.root / name).read_text())
        mutate(data)
        with self.assertRaisesRegex((ValueError, KeyError), code):
            review.inspect_package(self.root, name, data, set() if seen is None else seen)

    def test_baseline_is_read_only(self):
        before = {str(p): p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        result = review.run(self.root)
        self.assertEqual((result['entities'], result['relations']), (152, 465))
        self.assertEqual((result['crossProgrammePairs'], result['existingComparisons']), (54, 444))
        self.assertFalse(result['publishable'])
        self.assertEqual(before, {str(p): p.read_bytes() for p in self.root.rglob('*') if p.is_file()})

    def test_duplicate_json_keys(self):
        with self.assertRaisesRegex(ValueError, 'DUPLICATE_JSON_KEY'):
            review.strict_json('{"a":1,"a":2}')

    def test_nonfinite_json(self):
        with self.assertRaisesRegex(ValueError, 'NONFINITE_JSON_NUMBER'):
            review.strict_json('{"a":NaN}')

    def test_duplicate_entity(self):
        self.package(lambda d: d['entities'].append(copy.deepcopy(d['entities'][0])), 'DUPLICATE_ENTITY_ID')

    def test_global_duplicate_id(self):
        data = json.loads((self.root / next(iter(review.PACKAGES))).read_text())
        self.package(lambda d: None, 'DUPLICATE_ENTITY_ID', {data['entities'][0]['id']})

    def test_wrong_kind_namespace(self):
        self.package(lambda d: d['entities'][1].update(kind='concept'), 'ENTITY_KIND_NAMESPACE')

    def test_local_code_collision(self):
        self.package(lambda d: d['entities'][2].update(code=d['entities'][1]['code']), 'DUPLICATE_LOCAL_CODE')

    def test_wrong_programme(self):
        self.package(lambda d: d['programme'].update(id='cred:cppg'), 'PROGRAMME_OWNERSHIP')

    def test_wrong_programme_type(self):
        self.package(lambda d: d['programme'].update(type='program'), 'PROGRAMME_OWNERSHIP')

    def test_invented_criterion_version(self):
        self.package(lambda d: d['programme'].update(officialCriterionVersion='2026'), 'PROGRAMME_OWNERSHIP')

    def test_dangling_relation(self):
        self.package(lambda d: d['relations'][0].update(target='editorial:missing:x'), 'DANGLING_OR_CROSS_PACKAGE_EDGE')

    def test_cross_programme_relation(self):
        other = json.loads((self.root / list(review.PACKAGES)[1]).read_text())['entities'][1]['id']
        self.package(lambda d: d['relations'][0].update(target=other), 'DANGLING_OR_CROSS_PACKAGE_EDGE')

    def test_reversed_contains(self):
        def mutate(d):
            e=d['relations'][0];e['source'],e['target']=e['target'],e['source']
        self.package(mutate, 'RELATION_DIRECTION_OR_TYPE')

    def test_unknown_predicate(self):
        self.package(lambda d: d['relations'][0].update(predicate='sameAs'), 'UNKNOWN_EDITORIAL_PREDICATE')

    def test_duplicate_relation(self):
        self.package(lambda d: d['relations'].append(copy.deepcopy(d['relations'][0])), 'SELF_OR_DUPLICATE_RELATION')

    def test_canonical_entity_invention(self):
        self.package(lambda d: d['entities'][0].update(canonicalId='concept:invention'), 'CANONICAL_OR_REVIEW_ESCALATION')

    def test_canonical_relation_invention(self):
        self.package(lambda d: d['relations'][0].update(canonicalRelationId='relation:invention'), 'RELATION_ESCALATION')

    def test_relation_approval(self):
        self.package(lambda d: d['relations'][0].update(state='EXPERT_APPROVED'), 'RELATION_ESCALATION')

    def test_official_mapping(self):
        self.package(lambda d: d.update(officialMappings=[{'id':'x'}]), 'OFFICIAL_MAPPING_FORBIDDEN')

    def test_boolean_zero_does_not_pass_write_count(self):
        self.package(lambda d: d.update(canonicalWrites=False), 'WRITE_OR_EXECUTION_CLAIM')

    def test_publication(self):
        self.package(lambda d: d.update(publishable=True), 'PUBLICATION_OR_RIGHTS_ESCALATION')

    def test_rights_record_owner_substitution(self):
        self.package(lambda d: d['assetReviewRecords'][1].update(entityId=d['assetReviewRecords'][0]['entityId']), 'RIGHTS_OWNERSHIP_COVERAGE')

    def test_permission_invention(self):
        self.package(lambda d: d['assetReviewRecords'][0]['allowedActions'].update(display=True), 'RIGHTS_APPROVAL_FORBIDDEN')

    def test_wrong_json_pointer(self):
        self.package(lambda d: d['entities'][1]['locator'].update(jsonPointer='/objectives/1'), 'ENTITY_POINTER_ID')

    def test_missing_anchor(self):
        self.package(lambda d: d['entities'][0]['locator'].update(fragment='missing'), 'MISSING_OR_DUPLICATE_ANCHOR')

    def test_parent_path_escape(self):
        self.package(lambda d: d['entities'][0]['locator'].update(file='../lesson.ko.md'), 'PATH_ESCAPE')

    def test_symlink_escape(self):
        (self.root/'outside').symlink_to(ROOT, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, 'SYMLINK_FORBIDDEN'):
            review.local(self.root, 'outside/AGENTS.md')

    def test_swapped_explanation_pair(self):
        def mutate(d):
            edges=[e for e in d['relations'] if e['predicate']=='hasExplanation']
            edges[0]['target'],edges[1]['target']=edges[1]['target'],edges[0]['target']
        self.package(mutate,'EXPLANATION_PAIRING')

    def test_same_typed_assessment_target_swap(self):
        def mutate(d):
            e=next(x for x in d['relations'] if x['predicate']=='usesConcept' and x['source'].startswith('editorial:question:'))
            e['target']=next(c['id'] for c in d['concepts'] if c['id']!=e['target'])
        self.package(mutate,'ASSESSMENT_GRAPH_DRIFT')

    def test_original_input_drift(self):
        path=self.root/next(iter(review.PACKAGES));path.write_bytes(path.read_bytes()+b' ')
        with self.assertRaisesRegex(ValueError,'REVIEW_INPUT_CHANGED'):
            review.run(self.root)

    def test_changed_answer_even_with_refreshed_package_hash(self):
        name=next(iter(review.PACKAGES));base=(self.root/name).parent
        self.change(str((base/'practice.ko.json').relative_to(self.root)),lambda d:d['questions'][0].update(modelAnswer='changed answer'))
        d=json.loads((self.root/name).read_text())
        next(f for f in d['files'] if f['path']=='practice.ko.json')['sha256']=hashlib.sha256((base/'practice.ko.json').read_bytes()).hexdigest()
        with self.assertRaisesRegex(ValueError,'ANSWER_TEXT_DRIFT'):
            review.inspect_package(self.root,name,d,set())

    def test_invented_definition(self):
        self.semantic(lambda d:d['packageConcepts'][0]['original'].update(definitionKo='changed'), 'PACKAGE_DEFINITION_OR_VERSION_DRIFT')

    def test_invented_existing_definition_version(self):
        self.semantic(lambda d:d['existingConcepts'][0].update(definitionVersion='approved-1'), 'EXISTING_SNAPSHOT_VERSION')

    def test_existing_membership_change(self):
        self.semantic(lambda d:d['existingConcepts'][0].update(programmeIds=['cred:cppg']), 'EXISTING_MEMBERSHIP_DRIFT')

    def test_invented_concept_support(self):
        self.semantic(lambda d:d['packageConcepts'][0].update(supportingEntities=[]), 'CONCEPT_SUPPORT_DRIFT')

    def test_invented_source_context(self):
        self.semantic(lambda d:d['packageConcepts'][0].update(contextReferences=[]), 'CONCEPT_SOURCE_CONTEXT_DRIFT')

    def test_lexical_same_as(self):
        self.semantic(lambda d:d['candidates'][0].update(proposedPredicate='sameAs'), 'CANDIDATE_DIRECTION_OR_PREDICATE')

    def test_invented_human(self):
        self.semantic(lambda d:d['candidates'][0].update(reviewer='fictional reviewer'), 'CANDIDATE_ESCALATION')

    def test_semantic_approval_invention(self):
        self.semantic(lambda d:d['candidates'][0].update(semanticEquivalenceApproved=True), 'CANDIDATE_ESCALATION')

    def test_reversed_prerequisite(self):
        def mutate(d):
            c=next(x for x in d['candidates'] if x['classification']=='PREREQUISITE')
            c['subject'],c['object']=c['object'],c['subject']
        self.semantic(mutate,'PREREQUISITE_ORIENTATION')

    def test_missing_cross_screen_pair(self):
        self.semantic(lambda d:d['crossProgrammeScreen'].pop(), 'CROSS_SCREEN_COVERAGE')

    def test_missing_existing_screen_pair(self):
        self.semantic(lambda d:d['existingScreen'].pop(), 'EXISTING_SCREEN_COVERAGE')

    def test_screen_cannot_hide_candidate(self):
        def mutate(d):
            next(x for x in d['existingScreen'] if x['candidateIds']).update(candidateIds=[])
        self.semantic(mutate, 'SCREEN_CANDIDATE_OMISSION')

    def test_synthetic_cannot_be_operational(self):
        self.semantic(lambda d:d['canonicalAvailability'].update(syntheticFixtureIdsAreNotOperational=False), 'UNSUPPORTED_CANONICAL_OR_RDF_CLAIM')

    def test_registry_cannot_turn_sw_program_into_credential_even_after_repin(self):
        name='content/bridges/handbook-v47/bridge.json'
        self.change(name,lambda d:next(x for x in d['programmes'] if x['programmeId'].startswith('prog:')).update(type='credential'))
        raw=(self.root/name).read_bytes()
        def repin(d):
            rec=next(x for x in d['files'] if x['path']==name)
            rec.update(sha256=hashlib.sha256(raw).hexdigest(),gitBlobSha=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())
        self.change(review.REVIEW/'inputs.json',repin)
        with self.assertRaisesRegex(ValueError,'PROGRAMME_TYPE_REGISTRY'):
            review.run(self.root)

    def test_saved_graph_cannot_omit_relation(self):
        self.change(review.REVIEW/'graph-audit.json',lambda d:d['packages'][0]['relations'].pop())
        with self.assertRaisesRegex(ValueError,'GRAPH_AUDIT_DRIFT'):
            review.run(self.root)

    def test_handoff_cannot_invent_definition(self):
        path=self.root/review.REVIEW/'handoff.ko.md'
        path.write_text(path.read_text().replace('자료가 가리키는 대상', '변경된 정의', 1))
        with self.assertRaisesRegex(ValueError, 'HANDOFF_RENDER_DRIFT'):
            review.run(self.root)

    def test_changed_candidate_reason_requires_matching_handoff(self):
        self.semantic(lambda d:d['candidates'][0].update(rationaleKo='새 근거 미반영'), 'HANDOFF_RENDER_DRIFT')

    def test_cli_fails_closed(self):
        (self.root/review.REVIEW/'semantic-review.json').unlink()
        proc=subprocess.run([sys.executable,str(ROOT/'scripts/four_package_ontology_review.py'),'--root',str(self.root)],capture_output=True,text=True)
        self.assertEqual(proc.returncode,1)
        self.assertEqual(json.loads(proc.stdout)['status'],'FAIL')


if __name__=='__main__':
    unittest.main()
