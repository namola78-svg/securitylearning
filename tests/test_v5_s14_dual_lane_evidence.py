"""S14 independent legacy-fixture / modern successor evidence provenance tests.

Tests use synthetic local files only; they do not run Actions or real suites.
"""
from __future__ import annotations
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
SPEC=importlib.util.spec_from_file_location("s14",
    ROOT/"scripts/verify_v5_s14_dual_lane_evidence.py")
gate=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(gate)

def create(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,ensure_ascii=False)+"\n",encoding="utf-8")
    return path

def unitlog(path,n):
    path.write_text(f"test_synthetic ... ok\n\nRan {n} tests in 0.02s\n\nOK\n",encoding="utf-8")
    return hashlib.sha256(path.read_bytes()).hexdigest()

class V5S14ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m=gate.strict_json((ROOT/gate.MANIFEST).read_bytes())

    def reject(self,mutate,why):
        obj=copy.deepcopy(self.m)
        mutate(obj)
        with self.assertRaisesRegex(ValueError,why):
            gate.validate_contract(obj)

    def test_01_three_lanes_remain_distinct_and_held(self):
        gate.validate_contract(self.m)
        self.assertNotEqual(self.m["lanes"]["historical"]["testHead"],
                            self.m["lanes"]["modernWindows"]["testHead"])
        self.assertEqual(self.m["authority"]["mainMerge"],"HOLD")

    def test_02_duplicate_json_key_rejected(self):
        with self.assertRaisesRegex(ValueError,"DUPLICATE_JSON_KEY"):
            gate.strict_json(b'{"x":1,"x":2}')

    def test_03_wrong_pr196_head_rejected(self):
        self.reject(lambda m:m.update(parentHead196="0"*40),
                    "SOURCE_CONTRACT_PARENT_DRIFT")

    def test_04_cannot_relabel_historic_as_full_commit(self):
        self.reject(lambda m:m["authority"].update(
            historicalFixtureIsFullHistoricCommit=True),"AUTHORITY_OR_CI_ESCALATION")

    def test_05_no_conflation_of_historic_and_modern_heads(self):
        self.reject(lambda m:m["lanes"]["historical"].update(testHead=gate.MODERN),
                    "HISTORICAL_LANE_CONTRACT_DRIFT")

    def test_06_modern_windows_head_tamper_rejected(self):
        self.reject(lambda m:m["lanes"]["modernWindows"].update(testHead=gate.HIST),
                    "MODERN_WINDOWS_LANE_CONTRACT_DRIFT")

    def test_07_docker_image_tamper_rejected(self):
        self.reject(lambda m:m["lanes"]["modernDocker"].update(imageId="sha256:"+"0"*64),
                    "MODERN_DOCKER_LANE_CONTRACT_DRIFT")

    def test_08_illicit_legacy_modern_pass_rejected(self):
        self.reject(lambda m:m["authority"].update(legacyValidatorsModernTree="PASS"),
                    "AUTHORITY_OR_CI_ESCALATION")

    def test_09_remote_ci_success_inflation_rejected(self):
        self.reject(lambda m:m["authority"].update(remoteActions="PASS"),
                    "AUTHORITY_OR_CI_ESCALATION")

    def test_10_main_merge_approval_rejected(self):
        self.reject(lambda m:m["authority"].update(mainMerge="READY"),
                    "AUTHORITY_OR_CI_ESCALATION")

    def test_11_scope_widening_rejected(self):
        self.reject(lambda m:m["expectedChangedPaths"].append(".github/workflows/ci.yml"),
                    "CHANGED_SOURCE_SCOPE_DRIFT")

class V5S14SyntheticEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base=Path(self.temp.name).resolve()

    def historical_fixture(self):
        entries={}
        for name,n in gate.HIST_GROUPS.items():
            log=self.base/(name+".log")
            digest=unitlog(log,n)
            entries[name]={"name":name,"exitCode":0,"expectedTests":n,
                           "actualTests":n,"passed":True,"log":str(log),
                           "logSha256":digest}
        fixture=create(self.base/"historical-fixture.json",{
            "status":"PASS_SCOPED_HISTORICAL_INPUT_FIXTURE_CONSTRUCTED",
            "head":gate.HIST,"uniqueHistoricalPaths":1179,
            "manifestEntries":{"seven":{"entries":1179},"six":{"entries":1080}},
            "sourceRepositoryChanged":False,"unmodifiedLegacyValidators":True,
            "legacyTestResults":"NOT_RUN","limits":"UNPINNED TEST HARNESS FROM PR185"}
        )
        summary=create(self.base/"host-summary.json",{
            "status":gate.HIST_STATUS,"sourceHead":gate.HIST,
            "historicalUniquePaths":1179,"historicalManifestRepinned":False,
            "originalCheckoutMutated":False,"currentSuccessorIntegrationVerified":False,
            "legacyTestGroups":list(entries.values()),"fixtureReport":str(fixture)})
        return summary

    def modern_windows_fixture(self):
        steps=[]
        for name,n in gate.WIN_GROUPS.items():
            log=self.base/(name+".log")
            digest=unitlog(log,n)
            steps.append({"name":name,"ok":True,"exit":0,
                          "expectedTests":n,"log":str(log),"sha256":digest})
        log=self.base/"s7-gate.log"
        digest=unitlog(log,1)
        steps.append({"name":"v5-s7-modern-integration","ok":True,"exit":0,
                      "expectedTests":0,"log":str(log),"sha256":digest})
        create(self.base/"v5-s7-modern-evaluation.json",{
            "status":gate.GATE_STATUS,"head":gate.MODERN})
        return create(self.base/"summary.json",{
            "status":gate.WIN_STATUS,"head":gate.MODERN,
            "runRoot":str(self.base),"steps":steps,
            "legacyModernTreeValidators":"HOLD_4_ERRORS_PRESERVED"})

    def modern_docker_fixture(self):
        evidence=self.base/"docker-evidence"
        evidence.mkdir(exist_ok=True)
        groups=[]
        for name,n in gate.DOCKER_GROUPS.items():
            path=evidence/(name+".log")
            digest=unitlog(path,n)
            groups.append({"name":name,"expected":n,"exit":0,
                          "passed":True,"log":"/evidence/"+path.name,"sha256":digest})
        gl=evidence/"v5-s7-gate.log"
        digest=unitlog(gl,1)
        create(evidence/"v5-s7-evaluation.json",{
            "status":gate.GATE_STATUS,"head":gate.MODERN})
        create(evidence/"summary.json",{
            "status":gate.DOCKER_STATUS,"pinnedHead":gate.MODERN,
            "headVerified":True,"sourceReadOnly":True,"networkDisabled":True,
            "legacyModernTreeValidators":"HOLD_4_ERRORS_PRESERVED",
            "groups":groups,"gate":{"passed":True,"exit":0,"status":gate.GATE_STATUS,
                 "log":"/evidence/"+gl.name,"sha256":digest}
        })
        return create(self.base/"host-docker-summary.json",{
            "status":gate.DOCKER_STATUS,"pinnedHead":gate.MODERN,
            "imageId":gate.IMAGE,"legacyModernTreeValidators":"HOLD_4_ERRORS_PRESERVED",
            "dockerEvidence":str(evidence/"summary.json")})

    def test_12_historical_fixture_positive_synthetic(self):
        result=gate.check_historical(self.historical_fixture())
        self.assertEqual(result["tests"],39)
        self.assertTrue(result["historicalFixtureOnly"])

    def test_13_historical_group_log_corruption_rejected(self):
        p=self.historical_fixture()
        data=gate.load(p)
        Path(data["legacyTestGroups"][0]["log"]).write_text("not a test",encoding="utf-8")
        with self.assertRaisesRegex(ValueError,"EVIDENCE_LOG_SHA256_DRIFT"):
            gate.check_historical(p)

    def test_14_windows_modern_positive_synthetic(self):
        result=gate.check_windows(self.modern_windows_fixture())
        self.assertEqual(result["tests"],63)

    def test_15_windows_group_lost_fails_closed(self):
        p=self.modern_windows_fixture()
        d=gate.load(p)
        d["steps"]=[x for x in d["steps"] if x["name"]!="s7-windows-markdown-contract"]
        create(p,d)
        with self.assertRaisesRegex(ValueError,"WINDOWS_TEST_GROUPS_MISSING"):
            gate.check_windows(p)

    def test_16_docker_modern_positive_synthetic(self):
        result=gate.check_docker(self.modern_docker_fixture())
        self.assertEqual(result["tests"],63)
        self.assertTrue(result["sourceReadOnly"])

    def test_17_docker_network_false_safety_claim_rejected(self):
        p=self.modern_docker_fixture()
        host=gate.load(p)
        summary=Path(host["dockerEvidence"])
        d=gate.load(summary)
        d["networkDisabled"]=False
        create(summary,d)
        with self.assertRaisesRegex(ValueError,"DOCKER_LANE_ISOLATION_OR_HEAD_MISMATCH"):
            gate.check_docker(p)

    def test_18_files_outside_runroot_are_forbidden(self):
        with tempfile.TemporaryDirectory() as external:
            outside=Path(external)/"unrelated.json"
            outside.write_text("{}",encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"EVIDENCE_OUTSIDE_RUNROOT_OR_SYMLINK"):
                gate.require_file_inside(self.base,str(outside))

if __name__=="__main__":
    unittest.main()
