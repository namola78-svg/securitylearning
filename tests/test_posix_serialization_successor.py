"""Regressions: native deterministic models agree with pinned source snapshots."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import editorial_review_handoff as handoff
import security_annotation_review as security
import seven_package_companion_integration as companions
import scheduling_navigation_integration as navigation

class SuccessorPortabilityTests(unittest.TestCase):
    def test_objective_review(self):
        result = handoff.check_packet(
            ROOT,
            ROOT / 'content/validation/review/objective-variants.json',
            ROOT / 'content/validation/review/OBJECTIVE_VARIANT_REVIEW_20261025.md')
        self.assertEqual(result['status'], 'PASS', result)

    def test_security_review(self):
        result = security.check(ROOT)
        self.assertEqual(result['status'], 'PASS', result)

    def test_seven_package(self):
        result = companions.validate(ROOT)
        self.assertEqual(result['status'], 'PASS', result)

    def test_scheduling_navigation(self):
        result = navigation.validate(ROOT)
        self.assertEqual(result['status'], 'PASS', result)

if __name__ == '__main__':
    unittest.main()
