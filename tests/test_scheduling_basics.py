"""Independent tick oracle and graph/approval boundary mutations."""
from pathlib import Path
import copy,hashlib,importlib.util,itertools,json,shutil,sys,tempfile,unittest
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
import scheduling_basics_review as review

def tick_oracle(jobs,policy,quantum):
    # Advance one unit, unlike the production event/slice implementation.
    remaining=[j['burst'] for j in jobs];ready=[i for i,j in enumerate(jobs) if j['arrival']==0];time=0;current=None;budget=0;start=0;timeline=[]
    while any(remaining):
        if current is None:
            if ready:
                current=ready.pop(0);start=time;budget=remaining[current] if policy=='FCFS' else quantum
            else:
                if timeline and timeline[-1]['job'] is None:timeline[-1]['end']+=1
                else:timeline.append({'job':None,'start':time,'end':time+1})
                time+=1;ready.extend(i for i,j in enumerate(jobs) if j['arrival']==time);continue
        remaining[current]-=1;budget-=1;time+=1;ready.extend(i for i,j in enumerate(jobs) if j['arrival']==time)
        if remaining[current]==0 or budget==0:
            timeline.append({'job':jobs[current]['job'],'start':start,'end':time})
            if remaining[current]:ready.append(current)
            current=None
    return timeline

class SchedulingBasicsTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);self.root=Path(temp.name)
        shutil.copytree(ROOT,self.root,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__','.git'));self.base=self.root/review.BASE
    def module(self,name):
        spec=importlib.util.spec_from_file_location('test_'+name,self.base/(name+'.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
    def change(self,name,fn,repin=False):
        p=self.base/name;d=json.loads(p.read_text());fn(d);p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
        if repin:
            p2=self.base/'learning-supplement.json';pkg=json.loads(p2.read_text());next(e for e in pkg['files'] if e['path']==name)['sha256']=hashlib.sha256(p.read_bytes()).hexdigest();p2.write_text(json.dumps(pkg,ensure_ascii=False,indent=2)+'\n')
    def fails(self,code):
        with self.assertRaisesRegex(ValueError,code):review.run(self.root)
    def test_baseline_is_read_only_and_separates_model_scope(self):
        before={p:p.read_bytes() for p in self.root.rglob('*') if p.is_file() and '__pycache__' not in p.parts};r=review.run(self.root)
        self.assertEqual((r['entities'],r['relations'],r['combinedAuthoredUniqueIds']),(38,125,309));self.assertEqual((r['modelCases'],r['authoredWorkloads'],r['realChildProcessesLaunched']),(6,3,0));self.assertFalse(r['kernelSchedulerObserved']);self.assertEqual(before,{p:p.read_bytes() for p in before})
    def test_independent_tick_oracle_324_small_schedules(self):
        model=self.module('scheduler_model');verify=self.module('verify_model');count=0
        for arrivals in itertools.product(range(3),repeat=2):
            for bursts in itertools.product(range(1,4),repeat=2):
                jobs=[{'job':n,'arrival':a,'burst':b} for n,a,b in zip(['A','B'],arrivals,bursts,strict=True)]
                for policy,q in [('FCFS',None),('RR',1),('RR',2),('RR',3)]:
                    r=model.schedule(jobs,policy,q);self.assertEqual(r['timeline'],tick_oracle(jobs,policy,q),(jobs,policy,q));verify.check_accounting(jobs,r);count+=1
        self.assertEqual(count,324);print('independent_tick_oracle_comparisons=324')
    def test_official_mapping_cannot_be_copied(self):
        self.change('learning-supplement.json',lambda d:d.update(officialMappings=[{'copiedFrom':'M06'}]));self.fails('SCHEMA_INVALID')
    def test_canonical_id_escalation_is_rejected(self):
        self.change('learning-supplement.json',lambda d:d['entities'][0].update(canonicalId='canon:invented'));self.fails('SCHEMA_INVALID')
    def test_missing_explanation_relation_is_rejected(self):
        self.change('learning-supplement.json',lambda d:d['relations'].remove(next(e for e in d['relations'] if e['predicate']=='hasExplanation')));self.fails('RELATION_OR_DECLARED_COUNT_DRIFT')
    def test_wrong_relation_direction_is_rejected(self):
        def reverse(d):
            e=next(e for e in d['relations'] if e['predicate']=='usesConcept');e['source'],e['target']=e['target'],e['source']
        self.change('learning-supplement.json',reverse);self.fails('RELATION_DOMAIN_OR_RANGE')
    def test_missing_rights_record_is_rejected(self):
        self.change('learning-supplement.json',lambda d:d['assetReviewRecords'].pop());self.fails('RIGHTS_COVERAGE')
    def test_old_queue_source_change_is_rejected(self):
        p=self.root/'content/drafts/info-process-engineer/c06/module.json';p.write_text(p.read_text()+'\n');self.fails('SOURCE_INPUT_CHANGED')
    def test_virtual_response_cannot_be_actual_measurement_identity(self):
        self.change('concept-connections.json',lambda d:d['connections'][2].update(candidateKind='SHARED_CORE_CANDIDATE'),True);self.fails('CONTEXT_SEMANTIC_ESCALATION')
    def test_wrong_boundary_oracle_is_rejected(self):
        self.change('model-cases.json',lambda d:d['cases'][5]['expected'].update(timeline=d['cases'][4]['expected']['timeline']))
        with self.assertRaisesRegex(AssertionError,'M3R:SCHEDULE_OR_METRIC_MISMATCH'):self.module('verify_model').run(self.base)
    def test_response_cannot_be_total_waiting(self):
        self.change('model-cases.json',lambda d:d['cases'][1]['expected']['metrics'][0].update(response=3))
        with self.assertRaisesRegex(AssertionError,'M1R:SCHEDULE_OR_METRIC_MISMATCH'):self.module('verify_model').run(self.base)
    def test_cpu_work_conservation_is_checked_independently(self):
        jobs=[{'job':'A','arrival':0,'burst':4},{'job':'B','arrival':2,'burst':1}];r=self.module('scheduler_model').schedule(jobs,'RR',2);r['timeline'][-1]['end']+=1
        with self.assertRaisesRegex(AssertionError,'CPU_WORK_NOT_CONSERVED'):self.module('verify_model').check_accounting(jobs,r)
    def test_arrival_origin_shift_preserves_elapsed_metrics(self):
        model=self.module('scheduler_model');jobs=[{'job':'A','arrival':0,'burst':4},{'job':'B','arrival':2,'burst':1}];before=copy.deepcopy(jobs)
        for policy,q in [('FCFS',None),('RR',2)]:
            a=model.schedule(jobs,policy,q);b=model.schedule([{**j,'arrival':j['arrival']+9} for j in jobs],policy,q)
            for x,y in zip(a['metrics'],b['metrics'],strict=True):
                for k in ['turnaround','waiting','response']:self.assertEqual(x[k],y[k])
            self.assertEqual(a['means'],b['means'])
        self.assertEqual(jobs,before)
    def test_nonpositive_or_boolean_quantum_is_rejected(self):
        model=self.module('scheduler_model');jobs=[{'job':'A','arrival':0,'burst':1}]
        for q in [0,-1,True,1.5]:
            with self.subTest(q=q),self.assertRaisesRegex(ValueError,'INVALID_QUANTUM'):model.schedule(jobs,'RR',q)
    def test_unknown_policy_or_duplicate_job_is_rejected(self):
        model=self.module('scheduler_model');j={'job':'A','arrival':0,'burst':1}
        with self.assertRaisesRegex(ValueError,'UNKNOWN_POLICY'):model.schedule([j],'SJF')
        with self.assertRaisesRegex(ValueError,'DUPLICATE_JOB'):model.schedule([j,j],'FCFS')
        for bad in [{**j,'arrival':-1},{**j,'burst':0},{**j,'arrival':True}]:
            with self.assertRaisesRegex(ValueError,'INVALID_JOB'):model.schedule([bad],'FCFS')
    def test_model_cannot_claim_kernel_observation(self):
        self.change('model-cases.json',lambda d:d['assumptions'].update(kernelSchedulerObserved=True));self.fails('SCHEMA_INVALID')
    def test_context_cannot_gain_expert_approval(self):
        self.change('concept-connections.json',lambda d:d.update(expertApproval='APPROVED'),True);self.fails('CONTEXT_APPROVAL_ESCALATION')
    def test_duplicate_inventory_cannot_hide_module(self):
        self.change('source-review.json',lambda d:d['moduleInventory'].__setitem__(1,d['moduleInventory'][0]),True);self.fails('INVENTORY_COUNT')
    def test_objective_without_supporting_block_is_rejected(self):
        def change(d):
            blocks={n['id'] for n in d['entities'] if n['kind']=='block'};edge=next(e for e in d['relations'] if e['source'] in blocks and e['predicate']=='targetsObjective' and e['target']==d['objectives'][3]['id']);edge['target']=d['objectives'][0]['id']
        self.change('learning-supplement.json',change);self.fails('OBJECTIVE_CHAIN_GAP')

if __name__=='__main__':unittest.main()
