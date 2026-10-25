"""Real-engine and isolation regressions for the existing locked schemas."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import four_package_schema_review as schema_review
from four_package_ontology_review import REVIEW


class FourPackageSchemaReviewTests(unittest.TestCase):
    def test_real_engine_eight_documents_and_24_rejected_mutations_are_read_only(self):
        manifest=json.loads((ROOT/REVIEW/'inputs.json').read_text())
        before={x['path']:(ROOT/x['path']).read_bytes() for x in manifest['files']}
        result=schema_review.validate(ROOT)
        self.assertEqual((result['schemaDocumentCount'],result['rejectedMutationCount']),(8,24))
        self.assertEqual(len(result['dependencies']),6)
        self.assertTrue(all(x['status']=='REJECTED_AS_EXPECTED' for x in result['mutationProbes']))
        self.assertFalse(result['publishable'])
        self.assertEqual(before,{name:(ROOT/name).read_bytes() for name in before})

    def test_local_references_are_allowed(self):
        schema_review.local_references_only({'$defs':{'a':{'$ref':'#/$defs/b'}}})

    def test_nested_external_ref_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'EXTERNAL_SCHEMA_REFERENCE'):
            schema_review.local_references_only({'allOf':[{'$ref':'https://example.invalid/schema'}]})

    def test_external_dynamic_ref_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'EXTERNAL_SCHEMA_REFERENCE'):
            schema_review.local_references_only({'properties':{'a':{'$dynamicRef':'file:///tmp/schema'}}})

    def test_nonstring_ref_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'EXTERNAL_SCHEMA_REFERENCE'):
            schema_review.local_references_only({'$ref':None})

    def test_wrong_installed_version_is_rejected(self):
        with patch.object(schema_review,'version',return_value='wrong-version'):
            with self.assertRaisesRegex(ValueError,'DEPENDENCY_VERSION_MISMATCH'):
                schema_review.validate(ROOT)

    def test_changed_lock_is_rejected(self):
        with tempfile.TemporaryDirectory() as dirname:
            root=Path(dirname)
            lock=root/schema_review.LOCK;lock.parent.mkdir(parents=True);lock.write_text('changed')
            with patch.object(schema_review,'run',return_value={'status':'PASS'}):
                with self.assertRaisesRegex(ValueError,'DEPENDENCY_LOCK_CHANGED'):
                    schema_review.validate(root)

    def test_cli_missing_input_returns_failure_json(self):
        with tempfile.TemporaryDirectory() as dirname:
            proc=subprocess.run([sys.executable,str(ROOT/'scripts/four_package_schema_review.py'),'--root',dirname],capture_output=True,text=True)
        self.assertEqual(proc.returncode,1)
        self.assertEqual(json.loads(proc.stdout)['status'],'FAIL')


if __name__=='__main__':
    unittest.main()
