"""Real engine and frozen handoff regressions; no teaching examples run."""
from pathlib import Path
import hashlib,json,shutil,subprocess,sys,tempfile,unittest
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
import five_package_schema_followup as review


class FollowupTests(unittest.TestCase):
    def copy(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);root=Path(tmp.name)
        shutil.copytree(ROOT,root,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__','.git'))
        return root

    def change(self,root,path,fn,refresh=True):
        p=root/path;value=json.loads(p.read_text());fn(value);p.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
        if refresh:
            mp=root/review.FOLLOWUP/'inputs.json';m=json.loads(mp.read_text());raw=p.read_bytes()
            for pin in m['files']:
                if pin['path']==str(path):pin.update(sha256=hashlib.sha256(raw).hexdigest(),gitBlobSha=review.blob(raw))
            mp.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')

    def test_real_engine_read_only_11_docs_32_mutations(self):
        before={str(p):p.read_bytes() for p in ROOT.rglob('*') if p.is_file() and '__pycache__' not in p.parts}
        result=review.validate(ROOT)
        self.assertEqual((result['schemaDocumentCount'],result['rejectedMutationCount']),(11,32))
        self.assertEqual((result['fourCandidateHandoff'],result['newContextHandoff']),(29,4))
        self.assertTrue(all(p['status']=='REJECTED_AS_EXPECTED' for p in result['mutationProbes']))
        self.assertEqual(before,{p:Path(p).read_bytes() for p in before})

    def test_import_file_changed(self):
        root=self.copy();p=root/'scripts/four_package_schema_review.py';p.write_text(p.read_text()+'# drift\n')
        with self.assertRaisesRegex(ValueError,'FOLLOWUP_INPUT_CHANGED'):review.validate(root)

    def test_wrong_upstream_head(self):
        root=self.copy();self.change(root,review.FOLLOWUP/'inputs.json',lambda d:d.update(upstreamPr116Head='0'*40),False)
        with self.assertRaisesRegex(ValueError,'FOLLOWUP_SOURCE_HEAD'):review.validate(root)

    def test_import_coverage_missing(self):
        root=self.copy();self.change(root,review.FOLLOWUP/'inputs.json',lambda d:d['verbatimImports'].pop(),False)
        with self.assertRaisesRegex(ValueError,'UPSTREAM_IMPORT_COVERAGE'):review.validate(root)

    def test_duplicate_import_does_not_replace_third_source(self):
        root=self.copy();self.change(root,review.FOLLOWUP/'inputs.json',lambda d:d['verbatimImports'].__setitem__(2,d['verbatimImports'][0]),False)
        with self.assertRaisesRegex(ValueError,'UPSTREAM_IMPORT_COVERAGE'):review.validate(root)

    def test_old_handoff_definition_change_even_after_hash_refresh(self):
        root=self.copy();p=root/review.FOUR_HANDOFF;p.write_text(p.read_text().replace('자료가 가리키는 대상','바뀐 정의',1))
        # Refresh only the follow-up transport pin so the renderer checks semantics.
        mp=root/review.FOLLOWUP/'inputs.json';m=json.loads(mp.read_text());raw=p.read_bytes()
        next(r for r in m['files'] if r['path']==str(review.FOUR_HANDOFF)).update(sha256=hashlib.sha256(raw).hexdigest(),gitBlobSha=review.blob(raw));mp.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
        with self.assertRaisesRegex(ValueError,'FOUR_HANDOFF_RENDER_DRIFT'):review.validate(root)

    def test_new_handoff_cannot_invent_approval(self):
        root=self.copy();p=root/review.HANDOFF;p.write_text(p.read_text().replace('검토자 null','검토자 승인됨',1))
        with self.assertRaisesRegex(ValueError,'FIVE_HANDOFF_RENDER_DRIFT'):review.validate(root)

    def test_new_handoff_cannot_omit_target_definition(self):
        root=self.copy();p=root/review.HANDOFF;lines=p.read_text().splitlines();heading=next(i for i,s in enumerate(lines) if s.startswith('### 목적어:'));i=next(i for i,s in enumerate(lines) if i>heading and s.startswith('- 정의:'));lines.pop(i);p.write_text('\n'.join(lines)+'\n')
        with self.assertRaisesRegex(ValueError,'FIVE_HANDOFF_RENDER_DRIFT'):review.validate(root)

    def test_missing_dependency_cli_fails_closed(self):
        p=subprocess.run([sys.executable,'-S',str(ROOT/'scripts/five_package_schema_followup.py')],capture_output=True,text=True)
        self.assertEqual(p.returncode,1);self.assertEqual(json.loads(p.stdout)['status'],'FAIL')

    def test_renderer_function_changed_after_transport_refresh(self):
        root=self.copy();path=Path('scripts/four_package_handoff_render.py');p=root/path;p.write_text(p.read_text().replace('def render_handoff(data):','def render_handoff(data):\n    marker = None',1))
        mp=root/review.FOLLOWUP/'inputs.json';m=json.loads(mp.read_text());raw=p.read_bytes();next(r for r in m['files'] if r['path']==str(path)).update(sha256=hashlib.sha256(raw).hexdigest(),gitBlobSha=review.blob(raw));mp.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
        with self.assertRaisesRegex(ValueError,'UPSTREAM_RENDERER_DRIFT'):review.validate(root)


if __name__=='__main__':unittest.main()
