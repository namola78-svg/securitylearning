"""Read-only V5-S2 review artifact exactness, without regenerating any evidence."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from editorial_review_handoff import build_packet, check_packet, render_markdown  # noqa: E402
from security_annotation_review import build as build_security, check as check_security, render as render_security  # noqa: E402

OBJECTIVE_JSON = ROOT / "content/validation/review/objective-variants.json"
OBJECTIVE_MD = ROOT / "content/validation/review/OBJECTIVE_VARIANT_REVIEW_20261025.md"
SECURITY_JSON = ROOT / "content/validation/review/security-annotations.json"
SECURITY_MD = ROOT / "content/validation/review/security-annotations.md"
FILES = (OBJECTIVE_JSON, OBJECTIVE_MD, SECURITY_JSON, SECURITY_MD)

class S2ReviewConsistencyTests(unittest.TestCase):
    def test_objective_review_json_matches_persisted_evidence(self):
        self.assertEqual(json.loads(OBJECTIVE_JSON.read_text(encoding="utf-8")),
                         build_packet(ROOT))

    def test_objective_review_markdown_matches_persisted_evidence(self):
        self.assertEqual(OBJECTIVE_MD.read_text(encoding="utf-8"),
                         render_markdown(build_packet(ROOT)))

    def test_objective_review_direct_gate_passes(self):
        result = check_packet(ROOT, OBJECTIVE_JSON, OBJECTIVE_MD)
        self.assertEqual(result["status"], "PASS", result.get("errors"))
        self.assertEqual(result["rightsStatus"], "UNKNOWN")
        self.assertEqual(result["expertReview"], "HOLD")
        self.assertFalse(result["publishable"])

    def test_security_review_json_matches_persisted_evidence(self):
        self.assertEqual(json.loads(SECURITY_JSON.read_text(encoding="utf-8")),
                         build_security(ROOT))

    def test_security_review_markdown_matches_persisted_evidence(self):
        self.assertEqual(SECURITY_MD.read_text(encoding="utf-8"),
                         render_security(build_security(ROOT)))

    def test_security_review_direct_gate_passes(self):
        result = check_security(ROOT)
        self.assertEqual(result["status"], "PASS", result.get("detail"))
        self.assertEqual(result["rightsStatus"], "UNKNOWN")
        self.assertEqual(result["publicationDecision"], "HOLD")
        self.assertFalse(result["publishable"])

    def test_four_stored_review_artifacts_are_not_rewritten(self):
        def digests():
            return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                    for p in FILES}
        before = digests()
        check_packet(ROOT, OBJECTIVE_JSON, OBJECTIVE_MD)
        check_security(ROOT)
        self.assertEqual(before, digests())

if __name__ == "__main__":
    unittest.main()
