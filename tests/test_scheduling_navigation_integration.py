"""Integration regressions for counts, provenance, graph direction and approval boundaries."""
from pathlib import Path
import hashlib
import json
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import scheduling_navigation_integration as nav


class SchedulingNavigationTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
        pins=nav.read(ROOT,nav.DIRECTORY/'inputs.json')['files']
        paths=[p['path'] for p in pins]+[str(p.relative_to(ROOT)) for p in (ROOT/nav.DIRECTORY).iterdir() if p.is_file()]
        for path in paths:
            target=self.root/path;target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(ROOT/path,target)

    def edit(self,path,change):
        p=self.root/path;d=json.loads(p.read_text());change(d);p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')

    def index(self,change):self.edit(nav.DIRECTORY/'index.json',change)

    def rejected(self):
        with self.assertRaises(ValueError):nav.validate(self.root)

    def test_baseline_and_no_runtime_execution_or_input_mutation(self):
        paths=[self.root/p['path'] for p in nav.read(self.root,nav.DIRECTORY/'inputs.json')['files']]
        before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
        with patch('subprocess.run',side_effect=AssertionError('no teaching execution')):
            result=nav.validate(self.root)
        self.assertEqual((result['preservedInputBlobs'],result['counts']['scopedUniqueEditorialIds']),(1230,384))
        self.assertEqual(result['newTeachingExecutions'],0)
        self.assertEqual(before,{p:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})

    def test_supplement_is_not_eighth_package(self):
        self.index(lambda d:d['counts'].update(independentPackages=8));self.rejected()

    def test_original_26_paths_cannot_disappear(self):
        self.index(lambda d:d['preservedNavigation']['packageObjectivePaths'].pop());self.rejected()

    def test_scheduling_goal_path_cannot_disappear(self):
        self.index(lambda d:d['schedulingObjectivePaths'].pop());self.rejected()

    def test_concept_question_path_cannot_invent_target(self):
        self.index(lambda d:d['schedulingConceptPaths'][0]['evidence'][0]['objectiveIds'].append('editorial:objective:invented'));self.rejected()

    def test_objective_context_cannot_be_recategorized_as_concept(self):
        self.index(lambda d:d['contextCandidateRefs'][1].update(targetKind='concept'));self.rejected()

    def test_context_cannot_become_canonical_related(self):
        self.index(lambda d:d['contextCandidateRefs'][0].update(canonicalPredicate='related'));self.rejected()

    def test_context_cannot_be_reversed(self):
        def reverse(d):
            e=d['contextCandidateRefs'][2]['original'];e['source'],e['target']=e['target'],e['source']
        self.index(reverse);self.rejected()

    def test_measurement_boundary_cannot_be_collapsed(self):
        self.index(lambda d:d['contextCandidateRefs'][2].update(boundaryDecision='SAME_MEASUREMENT'));self.rejected()

    def test_official_or_expert_or_rights_promotion_is_rejected(self):
        for key,value in [('officialMappings',[{'invented':True}]),('expertApproval','APPROVED'),('rightsStatus','AUTHORIZED'),('publishable',True),('canonicalApproval','APPROVED')]:
            with self.subTest(key=key):
                self.edit(nav.DIRECTORY/'index.json',lambda d:d.update({key:value}));self.rejected()
                shutil.copy2(ROOT/nav.DIRECTORY/'index.json',self.root/nav.DIRECTORY/'index.json')

    def test_parent_binding_cannot_be_rebased_silently(self):
        self.edit(nav.SCHEDULE,lambda d:d['parentBinding'].update(parentCommit=nav.HEADS['pr131']))
        with self.assertRaisesRegex(ValueError,'PARENT_BINDING_DRIFT'):nav.model(self.root)

    def test_duplicate_id_in_scheduling_is_rejected(self):
        self.edit(nav.SCHEDULE,lambda d:d['entities'][1].update(id=d['entities'][0]['id']))
        with self.assertRaisesRegex(ValueError,'DUPLICATE_ENTITY_ID'):nav.model(self.root)

    def test_cross_package_id_collision_is_rejected(self):
        old=nav.read(self.root,nav.PROCESS)['entities'][0]['id']
        def collide(d):
            original=d['entities'][0]['id'];d['entities'][0]['id']=old
            for e in d['relations']:
                for field in ['source','target']:
                    if e[field]==original:e[field]=old
        self.edit(nav.SCHEDULE,collide)
        with self.assertRaisesRegex(ValueError,'SCHEDULING_ID_COLLISION'):nav.model(self.root)

    def test_internal_relation_direction_is_rejected(self):
        def reverse(d):
            e=next(e for e in d['relations'] if e['predicate']=='targetsObjective');e['source'],e['target']=e['target'],e['source']
        self.edit(nav.SCHEDULE,reverse)
        with self.assertRaisesRegex(ValueError,'RELATION_DIRECTION'):nav.model(self.root)

    def test_dangling_internal_reference_is_rejected(self):
        self.edit(nav.SCHEDULE,lambda d:d['relations'][0].update(target='editorial:objective:missing'))
        with self.assertRaisesRegex(ValueError,'DANGLING_RELATION'):nav.model(self.root)

    def test_original_target_snapshot_drift_is_rejected(self):
        self.edit(nav.REVIEW,lambda d:d['selectedValues'][1]['value'].update(text='CPU policy approved'))
        with self.assertRaisesRegex(ValueError,'CONTEXT_SOURCE_DRIFT'):nav.model(self.root)

    def test_input_manifest_weakening_is_rejected(self):
        self.edit(nav.DIRECTORY/'inputs.json',lambda d:d.update(files=[]));self.rejected()

    def test_input_manifest_crlf_representation_is_accepted(self):
        p=self.root/nav.DIRECTORY/'inputs.json'
        p.write_bytes(p.read_bytes().replace(b'\r\n',b'\n').replace(b'\n',b'\r\n'))
        # The checkout's preserved upstream model has a separate baseline failure;
        # reaching it proves manifest and source pin checks accepted CRLF bytes.
        self.assertEqual(nav.validate(self.root)['preservedInputBlobs'],1230)

    def test_input_manifest_content_drift_is_rejected(self):
        p=self.root/nav.DIRECTORY/'inputs.json'
        p.write_bytes(p.read_bytes().replace(b'"scope":',b'"scopedrift":',1))
        with self.assertRaisesRegex(ValueError,'INPUT_MANIFEST_CHANGED'):nav.validate(self.root)

    def test_pinned_source_content_drift_is_rejected(self):
        p=self.root/'.github/workflows/content-integrity.yml'
        p.write_bytes(p.read_bytes()+b'\n')
        with self.assertRaisesRegex(ValueError,'SOURCE_CHANGED:.*content-integrity.yml'):nav.validate(self.root)

    def test_preserved_source_receipt_cannot_change(self):
        p=self.root/Path(nav.SCHEDULE).with_name('execution.receipt.json');p.write_text(p.read_text()+'\n');self.rejected()

    def test_duplicate_index_json_key_is_rejected(self):
        p=self.root/nav.DIRECTORY/'index.json';p.write_text('{"publishable":true,'+p.read_text()[1:]);self.rejected()

    def test_reader_claim_and_local_link_drift_is_rejected(self):
        p=self.root/nav.DIRECTORY/'README.ko.md';p.write_text(p.read_text()+'\nApproved\n');self.rejected()


if __name__=='__main__':unittest.main()
