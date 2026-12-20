import asyncio
import copy
import unittest
from repository_example import create_repository_example, SCHEMA
from test_manifest_receipts import fixture, receipt_fixture

def repository_fixture():
    bundle, scope = receipt_fixture()
    manifest, blobs = fixture(True)
    request = {k:v for k,v in scope.items() if k != "learnerId"}
    principal = {"userId":scope["learnerId"],"sessionId":"session:synthetic","expiresAt":2000}
    binding = {"contentId":scope["contentId"],"revisionRef":scope["revisionRef"]}
    data={"schema":SCHEMA,"provenance":"SYNTHETIC_TEST","readReceiptId":bundle["readReceiptId"],
          "generationBefore":"9007199254740993","generationAfter":"9007199254740993",
          "sessionId":principal["sessionId"],"learnerId":principal["userId"],"scope":scope,
          "observedAt":1000,"validUntil":1500,"manifest":manifest,"blobs":blobs,
          "inventory":[{k:a[k] for k in ("id","revision","sha256")} for a in manifest["assets"]],
          "sourceInventory":[{"sourceRef":"source:synthetic","sha256":"c"*64}],
          "sourceFacts":[{**binding,"sourceRef":"source:synthetic","sha256":"c"*64,"status":"SOURCE_VERIFIED","validFrom":800,"validUntil":1600,"recheckDue":1500}],
          "rightsFacts":[{**binding,"id":"rights:one","state":"AUTHORIZED","use":"LEARNING_EVIDENCE","validFrom":800,"validUntil":1600,"supersedes":None}],
          "reviewFact":{**binding,"id":"review:one","state":"PUBLISHABLE","reviewerRef":"reviewer:synthetic","reviewerActive":True,"approvedAt":900,"validFrom":800,"validUntil":1600},
          "receiptBundle":bundle,"permission":{"actorId":principal["userId"],"action":"RESPONSE","allowed":True,"validFrom":800,"validUntil":1600}}
    return request,principal,data

class RepositoryTests(unittest.IsolatedAsyncioTestCase):
    def make(self, *, principal=None, data=None, ticks=None, loader=None, auth=None, timeout=100):
        request,p,d=repository_fixture();p=principal if principal is not None else p;d=data if data is not None else d
        values=iter(ticks if ticks is not None else [1000,1000,1100])
        self.calls=[]
        async def default_auth():self.calls.append("principal");return p
        async def default_load(target,who):self.calls.append((copy.deepcopy(target),copy.deepcopy(who)));return d
        evaluate=create_repository_example(read_principal=auth or default_auth,read_set=loader or default_load,now=lambda:next(values),max_age_ms=300,read_timeout_ms=timeout)
        return request,evaluate
    async def test_positive_model_never_operational(self):
        request,evaluate=self.make();result=await evaluate(request)
        self.assertEqual(result["modelDecision"],"ELIGIBLE");self.assertEqual(result["decision"],"HOLD")
        for key in ("operationalAllowed","writeAllowed","projectionAllowed","contractApproved"):self.assertIs(result[key],False)
        self.assertEqual(self.calls[1][1]["userId"],repository_fixture()[1]["userId"])
    async def test_forged_client_fields_rejected_before_any_port(self):
        for key,value in (("learnerId","forged"),("rights","AUTHORIZED"),("snapshot",{}),("usable",True)):
            request,evaluate=self.make();request[key]=value
            with self.subTest(key=key):self.assertEqual((await evaluate(request))["modelDecision"],"REJECT");self.assertEqual(self.calls,[])
    async def test_unsupported_event_hold_without_port(self):
        for kind in ("REVIEW","CONFIDENCE_SELF_REPORT","INVALIDATION","CORRECTION"):
            request,evaluate=self.make();request["eventKind"]=kind
            self.assertEqual((await evaluate(request))["modelDecision"],"HOLD");self.assertEqual(self.calls,[])
    async def test_identifier_namespace_and_revision_malformed(self):
        for key,value in (("contentId","question:wrong"),("programmeId","credential:wrong"),("programmeVersionId","2026"),("revisionRef","v1"),("conceptId","topic:x")):
            request,evaluate=self.make();request[key]=value
            self.assertEqual((await evaluate(request))["modelDecision"],"REJECT");self.assertEqual(self.calls,[])
    async def test_owner_mismatch_rejects_after_valid_root(self):
        _,_,d=repository_fixture();d["learnerId"]="00000000-0000-4000-8000-000000000002"
        request,evaluate=self.make(data=d);self.assertEqual((await evaluate(request))["modelDecision"],"REJECT")
    async def test_stale_root_does_not_validate_owner_mismatch(self):
        _,_,d=repository_fixture();d["learnerId"]="00000000-0000-4000-8000-000000000002";d["validUntil"]=1000;d["receiptBundle"]["validUntil"]=1000
        request,evaluate=self.make(data=d);self.assertEqual((await evaluate(request))["modelDecision"],"HOLD")
    async def test_session_and_scope_mix_hold(self):
        for field in ("sessionId","scope"):
            _,_,d=repository_fixture()
            if field=="sessionId":d[field]="session:other"
            else:d[field]["programmeVersionId"]="standard:other"
            request,evaluate=self.make(data=d)
            with self.subTest(field=field):self.assertEqual((await evaluate(request))["modelDecision"],"HOLD")
    async def test_mixed_or_invalid_generation_holds(self):
        for value in ("9007199254740992",9007199254740993,"01","-1","１","9223372036854775808"):
            _,_,d=repository_fixture();d["generationAfter"]=value
            request,evaluate=self.make(data=d);self.assertEqual((await evaluate(request))["modelDecision"],"HOLD")
        _,_,d=repository_fixture();d["generationBefore"]="01";d["generationAfter"]="01"
        request,evaluate=self.make(data=d);self.assertEqual((await evaluate(request))["modelDecision"],"HOLD")
    async def test_inventory_missing_duplicate_extra_or_wrong_digest(self):
        for mode in ("missing","duplicate","extra","digest"):
            _,_,d=repository_fixture()
            if mode=="missing":d["inventory"].pop()
            elif mode=="duplicate":d["inventory"].append(copy.deepcopy(d["inventory"][0]))
            elif mode=="extra":d["inventory"].append({"id":"asset:missing","revision":"r1","sha256":"a"*64})
            else:d["inventory"][0]["sha256"]="a"*64
            request,evaluate=self.make(data=d)
            with self.subTest(mode=mode):self.assertEqual((await evaluate(request))["modelDecision"],"HOLD")
    async def test_manifest_bytes_or_scope_mutation_holds(self):
        for mode in ("bytes","title","programme","concept"):
            _,_,d=repository_fixture()
            if mode=="bytes":d["blobs"][("asset:body","r1")]=b"tampered"
            elif mode=="title":d["manifest"]["title"]="changed"
            elif mode=="programme":d["manifest"]["programmeId"]="prog:other"
            else:d["manifest"]["conceptIds"]=["concept:other"]
            request,evaluate=self.make(data=d)
            with self.subTest(mode=mode):self.assertEqual((await evaluate(request))["modelDecision"],"HOLD")
    async def test_read_receipt_id_and_time_must_match_bundle(self):
        for key,value in (("readReceiptId","read:other"),("observedAt",1001),("validUntil",1400)):
            _,_,d=repository_fixture();d[key]=value
            request,evaluate=self.make(data=d);self.assertEqual((await evaluate(request))["modelDecision"],"HOLD")
    async def test_principal_expires_during_read(self):
        _,p,_=repository_fixture();p["expiresAt"]=1100
        request,evaluate=self.make(principal=p);self.assertEqual((await evaluate(request))["modelDecision"],"HOLD")
    async def test_principal_expired_before_repository_read(self):
        _,p,_=repository_fixture();p["expiresAt"]=1000
        request,evaluate=self.make(principal=p);self.assertEqual((await evaluate(request))["modelDecision"],"HOLD");self.assertEqual(len(self.calls),1)
    async def test_backwards_clock(self):
        for ticks in ([1001,1000],[1000,1000,999]):
            request,evaluate=self.make(ticks=ticks);self.assertEqual((await evaluate(request))["modelDecision"],"HOLD")
    async def test_source_recheck_or_expiry_boundary(self):
        for key,value in (("recheckDue",1100),("validUntil",1100),("validFrom",1101),("status","WITHDRAWN")):
            _,_,d=repository_fixture();d["sourceFacts"][0][key]=value
            request,evaluate=self.make(data=d)
            with self.subTest(key=key):self.assertEqual((await evaluate(request))["modelDecision"],"HOLD")
    async def test_source_inventory_detects_omitted_fact(self):
        _,_,d=repository_fixture();d["sourceInventory"].append({"sourceRef":"source:two","sha256":"d"*64})
        request,evaluate=self.make(data=d);self.assertEqual((await evaluate(request))["modelDecision"],"HOLD")
    async def test_fact_wrong_revision_never_reuses_approval(self):
        for field in ("sourceFacts","rightsFacts","reviewFact"):
            _,_,d=repository_fixture();fact=d[field][0] if type(d[field])is list else d[field];fact["revisionRef"]="slcr1_"+"d"*64
            request,evaluate=self.make(data=d)
            with self.subTest(field=field):self.assertEqual((await evaluate(request))["modelDecision"],"HOLD")
    async def test_old_authorized_rights_do_not_override_current_denial(self):
        _,_,d=repository_fixture();new=copy.deepcopy(d["rightsFacts"][0]);new.update(id="rights:two",supersedes="rights:one",state="DENIED",validFrom=900);d["rightsFacts"].append(new)
        request,evaluate=self.make(data=d);self.assertEqual((await evaluate(request))["modelDecision"],"REJECT")
        d["rightsFacts"].reverse();request,evaluate=self.make(data=d);self.assertEqual((await evaluate(request))["modelDecision"],"REJECT")
    async def test_expired_denial_is_not_current_verified_denial(self):
        _,_,d=repository_fixture();d["rightsFacts"][0].update(state="DENIED",validUntil=1100)
        request,evaluate=self.make(data=d);self.assertEqual((await evaluate(request))["modelDecision"],"HOLD")
    async def test_rights_missing_fork_cycle_or_disconnected_hold(self):
        for mode in ("missing","fork","cycle","disconnected"):
            _,_,d=repository_fixture();root=d["rightsFacts"][0]
            if mode=="missing":root["supersedes"]="rights:missing"
            elif mode=="cycle":root["supersedes"]=root["id"]
            else:
                for i in range(2):
                    other=copy.deepcopy(root);other["id"]="rights:extra"+str(i);other["supersedes"]=root["id"] if mode=="fork" else None;d["rightsFacts"].append(other)
            request,evaluate=self.make(data=d)
            with self.subTest(mode=mode):self.assertEqual((await evaluate(request))["modelDecision"],"HOLD")
    async def test_rights_wrong_use_or_unsupported_state_hold(self):
        for key,value in (("use","PUBLICATION"),("state","RESTRICTED"),("state","UNKNOWN"),("state","UNRECOGNIZED")):
            _,_,d=repository_fixture();d["rightsFacts"][0][key]=value
            request,evaluate=self.make(data=d);self.assertEqual((await evaluate(request))["modelDecision"],"HOLD")
    async def test_inactive_or_future_review_hold(self):
        for key,value in (("reviewerActive",False),("reviewerActive","true"),("approvedAt",1101),("validUntil",1100),("state","PROPOSED")):
            _,_,d=repository_fixture();d["reviewFact"][key]=value
            request,evaluate=self.make(data=d);self.assertEqual((await evaluate(request))["modelDecision"],"HOLD")
    async def test_explicit_permission_denial_beats_missing_source(self):
        _,_,d=repository_fixture();d["permission"]["allowed"]=False;d["sourceFacts"]=[]
        request,evaluate=self.make(data=d);self.assertEqual((await evaluate(request))["modelDecision"],"REJECT")
    async def test_stale_permission_denial_holds(self):
        _,_,d=repository_fixture();d["permission"].update(allowed=False,validUntil=1100)
        request,evaluate=self.make(data=d);self.assertEqual((await evaluate(request))["modelDecision"],"HOLD")
    async def test_dependency_exceptions_are_private_hold(self):
        async def failing(*args):raise RuntimeError("secret raw backend value")
        for auth,loader in ((failing,None),(None,failing)):
            request,evaluate=self.make(auth=auth,loader=loader);result=await evaluate(request)
            self.assertEqual(result["modelDecision"],"HOLD");self.assertNotIn("secret",str(result))
    async def test_cooperative_timeout_cancels_read(self):
        cancelled=asyncio.Event()
        async def blocking(*args):
            try:await asyncio.Event().wait()
            finally:cancelled.set()
        request,evaluate=self.make(loader=blocking,timeout=10);result=await evaluate(request)
        self.assertEqual(result["modelDecision"],"HOLD");self.assertTrue(cancelled.is_set())
    async def test_caller_cancellation_propagates_without_write(self):
        entered=asyncio.Event();cancelled=asyncio.Event()
        async def blocking(*args):
            entered.set()
            try:await asyncio.Event().wait()
            finally:cancelled.set()
        request,evaluate=self.make(loader=blocking)
        task=asyncio.create_task(evaluate(request));await entered.wait();task.cancel()
        with self.assertRaises(asyncio.CancelledError):await task
        self.assertTrue(cancelled.is_set())
    async def test_request_and_principal_are_defensively_copied(self):
        request,p,d=repository_fixture()
        async def auth():request["conceptId"]="concept:mutated-after-parse";return p
        async def loader(target,who):
            target["conceptId"]="concept:mutated-port";who["expiresAt"]=0;return d
        original={k:v for k,v in d["scope"].items() if k!="learnerId"}
        _,evaluate=self.make(auth=auth,loader=loader)
        result=await evaluate(request)
        self.assertEqual(result["modelDecision"],"ELIGIBLE");self.assertNotEqual(request,original);self.assertEqual(p["expiresAt"],2000)

if __name__=="__main__":unittest.main(verbosity=2)
