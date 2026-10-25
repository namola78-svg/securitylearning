"""Source-chain mutations cannot create evidence, approvals or source identity."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import four_package_source_chain as chain


class FourPackageSourceChainTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)
        for name in [str(chain.CHAIN),str(chain.REVIEW/'source-chain.ko.md'),chain.SNAPSHOT,chain.CATALOG,str(chain.REVIEW/'semantic-review.json')]:
            p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/name,p)

    def change(self,mutate,code):
        p=self.root/chain.CHAIN;d=json.loads(p.read_text());mutate(d);p.write_text(json.dumps(d,ensure_ascii=False))
        with self.assertRaisesRegex(ValueError,code):chain.validate_chain(self.root)

    def test_complete_captured_chain_is_read_only_without_claiming_a_new_raw_check(self):
        before={str(p):p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        d=chain.validate_chain(self.root)
        self.assertEqual((d['handbookReferences'],d['uniqueHandbookEvidenceEntities'],d['additionalRecoveredEntities']),(52,39,11))
        self.assertEqual((d['catalogDefinitions'],d['catalogSubjectBindings']),(17,17))
        self.assertEqual(set(d['rawSourceChecks'].values()),{'NOT_PROVIDED'})
        self.assertFalse(d['publishable']);self.assertEqual(before,{str(p):p.read_bytes() for p in self.root.rglob('*') if p.is_file()})

    def test_wrong_source_version(self):
        self.change(lambda d:d['source'].update(versionId=48),'SOURCE_SNAPSHOT_IDENTITY')

    def test_wrong_source_blob(self):
        self.change(lambda d:d['catalogSources'][0].update(blobSha='0'*40),'CATALOG_SOURCE_BLOBS')

    def test_missing_recovered_entity(self):
        self.change(lambda d:d['additionalHandbookEntities'].pop(),'ADDITIONAL_CAPTURE_COVERAGE')

    def test_changed_recovered_value(self):
        self.change(lambda d:d['additionalHandbookEntities'][0]['value'].update(title='changed'),'ADDITIONAL_CAPTURE_CHANGED')

    def test_rehashed_recovered_value_still_cannot_replace_the_fixed_capture(self):
        def mutate(d):
            r=d['additionalHandbookEntities'][0];r['value']['title']='changed';r['valueSha256']=chain.digest(r['value'])
        self.change(mutate,'ADDITIONAL_CAPTURE_CHANGED')

    def test_wrong_recovered_id(self):
        self.change(lambda d:d['additionalHandbookEntities'][0]['value'].update(id='editorial:lesson:invented'),'ADDITIONAL_CAPTURE_CHANGED')

    def test_omitted_handbook_reference(self):
        self.change(lambda d:d['handbookBindings'][0]['references'].pop(),'HANDBOOK_BINDING_DRIFT')

    def test_wrong_handbook_reference_role(self):
        self.change(lambda d:d['handbookBindings'][0]['references'][0].update(role='definitionEvidenceIds'),'HANDBOOK_BINDING_DRIFT')

    def test_reference_to_another_valid_entity(self):
        self.change(lambda d:d['handbookBindings'][0]['references'][0].update(id=d['handbookBindings'][1]['references'][0]['id']),'HANDBOOK_BINDING_DRIFT')

    def test_missing_catalog_binding(self):
        self.change(lambda d:d['catalogBindings'].pop(),'CATALOG_BINDING_COVERAGE')

    def test_catalog_definition_replacement(self):
        self.change(lambda d:d['catalogBindings'][0]['original'].update(definitionKo='changed'),'CATALOG_DEFINITION_DRIFT')

    def test_catalog_subject_replacement(self):
        self.change(lambda d:d['catalogBindings'][0]['subject'].update(targetId='C02'),'SUBJECT_BINDING_HASH')

    def test_subject_hash_replacement(self):
        self.change(lambda d:d['catalogBindings'][0].update(subjectBindingSha256='0'*64),'SUBJECT_BINDING_HASH')

    def test_historical_reviewer_invention(self):
        self.change(lambda d:d['catalogBindings'][0]['humanReview'].update(reviewerName='invented reviewer'),'HISTORICAL_REVIEW_PROMOTION')

    def test_historical_decision_invention(self):
        self.change(lambda d:d['catalogBindings'][0]['humanReview'].update(decision='APPROVED'),'HISTORICAL_REVIEW_PROMOTION')

    def test_canonical_approval_invention(self):
        self.change(lambda d:d['catalogBindings'][0].update(canonicalApproval=True),'HISTORICAL_REVIEW_PROMOTION')

    def test_boolean_write_count_cannot_masquerade_as_zero(self):
        self.change(lambda d:d.update(canonicalWrites=False),'SOURCE_CHAIN_ESCALATION')

    def test_rendered_report_cannot_claim_approval(self):
        p=self.root/chain.REVIEW/'source-chain.ko.md';p.write_text(p.read_text()+'APPROVED')
        with self.assertRaisesRegex(ValueError,'SOURCE_CHAIN_RENDER_DRIFT'):chain.validate_chain(self.root)

    def test_wrong_raw_handbook_bytes(self):
        p=self.root/'wrong.html';p.write_text('wrong raw source')
        with self.assertRaisesRegex(ValueError,'RAW_HANDBOOK_HASH'):chain.validate_chain(self.root,handbook=p)

    def test_wrong_raw_catalog_bytes(self):
        p=self.root/'wrong.json';p.write_text('{}')
        with self.assertRaisesRegex(ValueError,'RAW_CATALOG_BLOB'):chain.validate_chain(self.root,drafts=p)

    def test_cli_missing_parent_review_fails_closed(self):
        p=subprocess.run([sys.executable,str(ROOT/'scripts/four_package_source_chain.py'),'--root',str(self.root)],capture_output=True,text=True)
        self.assertEqual(p.returncode,1);self.assertEqual(json.loads(p.stdout)['status'],'FAIL')


if __name__=='__main__':unittest.main()
