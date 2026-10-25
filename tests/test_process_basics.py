"""Graph/approval mutations and real owned-process cleanup probes on disposable copies."""
from pathlib import Path
import hashlib,importlib.util,json,shutil,subprocess,sys,tempfile,unittest
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
import process_basics_review as review

class ProcessBasicsTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);self.root=Path(temp.name)
        shutil.copytree(ROOT,self.root,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__','.git'));self.base=self.root/review.BASE
    def change(self,name,fn,repin=False):
        p=self.base/name;d=json.loads(p.read_text());fn(d);p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
        if repin:
            q=self.base/'learning-supplement.json';package=json.loads(q.read_text())
            next(e for e in package['files'] if e['path']==name)['sha256']=hashlib.sha256(p.read_bytes()).hexdigest();q.write_text(json.dumps(package,ensure_ascii=False,indent=2)+'\n')
    def fails(self,message):
        with self.assertRaisesRegex(ValueError,message):review.run(self.root)
    def lab(self):
        spec=importlib.util.spec_from_file_location('test_process_lab',self.base/'verify_lab.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
    def tracked(self):
        children=[]
        def create(*a,**kw):
            p=subprocess.Popen(*a,**kw);children.append(p);return p
        return children,create
    def test_baseline_is_read_only_and_keeps_counts_separate(self):
        before={p:p.read_bytes() for p in self.root.rglob('*') if p.is_file() and '__pycache__' not in p.parts};r=review.run(self.root)
        self.assertEqual((r['entities'],r['relations'],r['combinedAuthoredUniqueIds']),(38,120,271));self.assertEqual((r['preservedProgrammePackages'],r['ownedChildProcesses'],r['declaredModelCases']),(5,2,3));self.assertFalse(r['kernelStateTraceObserved']);self.assertTrue(r['childrenReaped']);self.assertEqual(before,{p:p.read_bytes() for p in before})
    def test_official_mapping_escalation_is_rejected(self):
        self.change('learning-supplement.json',lambda d:d.update(officialMappings=[{'copiedFrom':'C12'}]));self.fails('SCHEMA_INVALID')
    def test_canonical_id_invention_is_rejected(self):
        self.change('learning-supplement.json',lambda d:d['entities'][0].update(canonicalId='canon:invented'));self.fails('SCHEMA_INVALID')
    def test_missing_explanation_edge_is_rejected(self):
        self.change('learning-supplement.json',lambda d:d['relations'].remove(next(e for e in d['relations'] if e['predicate']=='hasExplanation')));self.fails('RELATION_OR_DECLARED_COUNT_DRIFT')
    def test_reversed_relation_kind_is_rejected(self):
        def reverse(d):
            e=next(e for e in d['relations'] if e['predicate']=='usesConcept');e['source'],e['target']=e['target'],e['source']
        self.change('learning-supplement.json',reverse);self.fails('RELATION_DOMAIN_OR_RANGE')
    def test_missing_rights_record_is_rejected(self):
        self.change('learning-supplement.json',lambda d:d['assetReviewRecords'].pop());self.fails('RIGHTS_COVERAGE')
    def test_changed_original_module_is_rejected(self):
        p=self.root/'content/drafts/info-process-engineer/c12/module.json';p.write_text(p.read_text()+'\n');self.fails('SOURCE_INPUT_CHANGED')
    def test_pid_and_device_key_cannot_be_shared_core(self):
        self.change('concept-connections.json',lambda d:d['connections'][1].update(candidateKind='SHARED_CORE_CANDIDATE'),True);self.fails('CONTEXT_SEMANTIC_ESCALATION')
    def test_wrong_io_completion_prediction_is_rejected(self):
        self.change('lab-cases.json',lambda d:d['modelCases'][0]['expected']['states'].__setitem__(3,'RUNNING'))
        with self.assertRaisesRegex(AssertionError,'T1:MODEL_TRACE_MISMATCH'):self.lab().run(self.base)
    def test_terminated_state_cannot_dispatch(self):
        spec=importlib.util.spec_from_file_location('test_state_model',self.base/'state_model.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);r=m.trace('TERMINATED',['dispatch']);self.assertFalse(r['accepted']);self.assertEqual(r['states'],['TERMINATED'])
    def test_timeout_reaps_both_owned_children(self):
        (self.base/'child_program.py').write_text('import time\ntime.sleep(30)\n');children,create=self.tracked()
        with self.assertRaises(subprocess.TimeoutExpired):self.lab().run(self.base,timeout_seconds=.2,popen_factory=create)
        self.assertEqual(len(children),2);self.assertTrue(all(p.poll() is not None for p in children))
    def test_wrong_exit_expectation_still_reaps_children(self):
        self.change('lab-cases.json',lambda d:d['processCases'][1].update(expectedReturnCode=0));children,create=self.tracked()
        with self.assertRaisesRegex(AssertionError,'P2:EXIT_OR_LABEL_MISMATCH'):self.lab().run(self.base,popen_factory=create)
        self.assertTrue(all(p.poll() is not None for p in children))
    def test_fake_pid_rejects_and_cleans_unfinished_sibling(self):
        p=self.base/'child_program.py';p.write_text(p.read_text().replace('os.getpid()','0'));children,create=self.tracked()
        with self.assertRaisesRegex(AssertionError,'PID_OR_PARENT_MISMATCH'):self.lab().run(self.base,popen_factory=create)
        self.assertEqual(len(children),2);self.assertTrue(all(p.poll() is not None for p in children))
    def test_model_cannot_claim_kernel_observation(self):
        self.change('lab-cases.json',lambda d:d.update(kernelStateTraceObserved=True));self.fails('SCHEMA_INVALID')
    def test_context_expert_approval_cannot_be_escalated(self):
        self.change('concept-connections.json',lambda d:d.update(expertApproval='APPROVED'),True);self.fails('CONTEXT_APPROVAL_ESCALATION')
    def test_duplicate_inventory_row_cannot_hide_module(self):
        self.change('source-review.json',lambda d:d['moduleInventory'].__setitem__(1,d['moduleInventory'][0]),True);self.fails('INVENTORY_COUNT')
    def test_objective_without_supporting_block_is_rejected(self):
        def change(d):
            lo4=d['objectives'][3]['id'];lo1=d['objectives'][0]['id'];blocks={n['id'] for n in d['entities'] if n['kind']=='block'};edge=next(e for e in d['relations'] if e['source'] in blocks and e['predicate']=='targetsObjective' and e['target']==lo4);edge['target']=lo1
        self.change('learning-supplement.json',change);self.fails('OBJECTIVE_CHAIN_GAP')

if __name__=='__main__':unittest.main()
