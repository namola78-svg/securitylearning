import hashlib
import unittest
from contract_reference import proposed_revision, model_event, PROFILES, BASE

def packet(**changes):
    return dict({"contentId": "content:synthetic-contract", "rowVersion": "9007199254740993", "manifestDigest": "a" * 64}, **changes)

def facts(event):
    return {k: {"usable": True, "verdict": "ELIGIBLE"} for k in PROFILES[event]}

class RevisionTests(unittest.TestCase):
    def test_explicit_bytes_vector(self):
        raw = b'SecurityLearning.ContentRevision.v1\x00["content:synthetic-contract","9007199254740993","' + b'a'*64 + b'"]'
        self.assertEqual(proposed_revision(packet()), "slcr1_" + hashlib.sha256(raw).hexdigest())
    def test_key_order_independent(self):
        self.assertEqual(proposed_revision(packet()), proposed_revision(dict(reversed(list(packet().items())))))
    def test_bigint_max(self):
        self.assertTrue(proposed_revision(packet(rowVersion="9223372036854775807")).startswith("slcr1_"))
    def test_bigints_do_not_collapse(self):
        self.assertNotEqual(proposed_revision(packet()), proposed_revision(packet(rowVersion="9007199254740992")))
    def test_each_bound_component_changes_reference(self):
        original = proposed_revision(packet())
        for change in ({"contentId": "content:other"}, {"rowVersion": "9007199254740994"}, {"manifestDigest": "b"*64}):
            with self.subTest(change=change): self.assertNotEqual(original, proposed_revision(packet(**change)))
    def test_invalid_generations(self):
        for value in (1, 1.0, True, None, "0", "-1", "01", "1.0", "1e3", " 1", "1\n", "１", "9223372036854775808", "1"*100):
            with self.subTest(value=value), self.assertRaises(ValueError): proposed_revision(packet(rowVersion=value))
    def test_invalid_ids(self):
        for value in ("content:", "credential:x", "content:x\n", "content:한글", None):
            with self.subTest(value=value), self.assertRaises(ValueError): proposed_revision(packet(contentId=value))
    def test_invalid_digests(self):
        for value in ("A"*64, "a"*63, "g"*64, "a"*64+"\n", None):
            with self.subTest(value=value), self.assertRaises(ValueError): proposed_revision(packet(manifestDigest=value))
    def test_extra_client_field(self):
        with self.assertRaises(ValueError): proposed_revision(packet(approved=True))
    def test_missing_field(self):
        value=packet();del value["rowVersion"]
        with self.assertRaises(ValueError): proposed_revision(value)

class EventTests(unittest.TestCase):
    def test_exact_six_dto_events(self):
        self.assertEqual(set(PROFILES), {"ATTEMPT", "RESPONSE", "CONFIDENCE_SELF_REPORT", "REVIEW", "INVALIDATION", "CORRECTION"})
    def test_every_profile_preserves_common_gates(self):
        for required in PROFILES.values(): self.assertTrue(BASE <= required)
    def test_every_positive_example_remains_operational_hold(self):
        for event in PROFILES:
            result=model_event(event, facts(event))
            self.assertEqual(result["modelDecision"], "ELIGIBLE")
            self.assertEqual(result["decision"], "HOLD")
            for key in ("profileApproved", "operationalAllowed", "writeAllowed", "projectionAllowed"): self.assertIs(result[key], False)
    def test_every_required_gate_missing_holds(self):
        for event, required in PROFILES.items():
            for gate in required:
                value=facts(event);del value[gate]
                with self.subTest(event=event,gate=gate): self.assertEqual(model_event(event,value)["modelDecision"],"HOLD")
    def test_usable_reject_beats_hold_and_order(self):
        for event in PROFILES:
            value=facts(event);value["RIGHTS"]["verdict"]="REJECT";value["SOURCE"]["verdict"]="HOLD"
            self.assertEqual(model_event(event,value)["modelDecision"],"REJECT")
            self.assertEqual(model_event(event,dict(reversed(list(value.items()))))["modelDecision"],"REJECT")
    def test_unusable_reject_is_not_verified_rejection(self):
        for event in PROFILES:
            value=facts(event);value["RIGHTS"]={"usable":False,"verdict":"REJECT"}
            self.assertEqual(model_event(event,value)["modelDecision"],"HOLD")
    def test_verified_reject_still_beats_missing_gate(self):
        for event in PROFILES:
            value=facts(event);value["RIGHTS"]["verdict"]="REJECT";del value["SOURCE"]
            result=model_event(event,value)
            self.assertEqual(result["modelDecision"],"REJECT")
            self.assertEqual(result["decision"],"REJECT")
            self.assertIs(result["writeAllowed"],False)
    def test_invalid_root_precedes_assertions(self):
        value=facts("ATTEMPT");value["RIGHTS"]["verdict"]="REJECT"
        self.assertEqual(model_event("ATTEMPT",value,root_valid=False)["modelDecision"],"HOLD")
    def test_no_unknown_event_fallback(self):
        for event in ("read", "REVIEW ", "attempt", "", None, []): self.assertEqual(model_event(event,{})["modelDecision"],"HOLD")
    def test_score_does_not_replace_assessment(self):
        value=facts("RESPONSE");del value["ASSESSMENT"];value["clientScore"]={"usable":True,"verdict":"ELIGIBLE"}
        self.assertEqual(model_event("RESPONSE",value)["modelDecision"],"HOLD")
    def test_confidence_is_not_an_assessment_profile(self):
        self.assertNotIn("ASSESSMENT",PROFILES["CONFIDENCE_SELF_REPORT"])
        self.assertIn("SELF_REPORT_PROVENANCE",PROFILES["CONFIDENCE_SELF_REPORT"])
    def test_correction_requires_full_replacement_profile(self):
        value=facts("CORRECTION");del value["REPLACEMENT_PROFILE"]
        self.assertEqual(model_event("CORRECTION",value)["modelDecision"],"HOLD")
    def test_invalid_truthy_and_verdict_hold(self):
        for fact in ({"usable":"true","verdict":"REJECT"},{"usable":True,"verdict":"APPROVED"},None):
            value=facts("REVIEW");value["SOURCE"]=fact
            self.assertEqual(model_event("REVIEW",value)["modelDecision"],"HOLD")

if __name__ == "__main__": unittest.main(verbosity=2)
