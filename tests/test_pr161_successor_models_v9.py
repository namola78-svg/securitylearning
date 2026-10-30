"""PR #161 scoped successor model regressions (not historical pin gate).

The immutable original + successor source contract must be verified separately.
These tests NEVER suppress or override the legacy gate. They validate current
candidate models after that provenance step, with in-memory negative fixtures.
No calls to Git, GitHub, network, publication services or write APIs.
"""
from __future__ import annotations

import copy
import importlib
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

MODULES = {
    "seven_package": "seven_package_companion_integration",
    "scheduling_navigation": "scheduling_navigation_integration",
}
CASES = (
    "index_drift", "publishable_escalation", "schema_incompatible",
    "reader_drift", "out_of_scope_link",
)


def evaluate(name: str) -> int:
    """Assert scoped equality, schema, document links and nonauthority."""
    from jsonschema import Draft202012Validator
    from referencing import Registry
    import content_integrity
    from content_schema_validation import deny_retrieval, reject_external_refs

    mod = importlib.import_module(MODULES[name])
    model = mod.model(ROOT)
    index = mod.read(ROOT, mod.DIRECTORY / "index.json")
    if model != index:
        raise AssertionError("INDEX_DRIFT")
    for key, value in {
        "canonicalWrites": 0,
        "learnerEvidenceWrites": 0,
        "publicationDecision": "HOLD",
        "rightsStatus": "UNKNOWN",
        "publishable": False,
        "officialMappings": [],
        "reviewer": None,
    }.items():
        if model.get(key) != value:
            raise AssertionError(f"AUTHORITY_BOUNDARY_CHANGED:{key}")
    schema = mod.read(ROOT, mod.DIRECTORY / "integration.schema.json")
    reject_external_refs(schema)
    Draft202012Validator.check_schema(schema)
    if list(Draft202012Validator(schema, registry=Registry(retrieve=deny_retrieval)).iter_errors(index)):
        raise AssertionError("SCHEMA_INVALID")
    page = ROOT / mod.DIRECTORY / "README.ko.md"
    if page.read_text(encoding="utf-8") != mod.render(model):
        raise AssertionError("READER_DRIFT")
    pages = [page]
    if name == "scheduling_navigation":
        pages.append(ROOT / mod.DIRECTORY / "semantic-review.ko.md")
    checker = content_integrity.Checker(ROOT)
    links = 0
    for one in pages:
        for ref in content_integrity.markdown_links(one.read_text(encoding="utf-8")):
            checker.local(one.parent, ref, one, "successor-v9-link")
            links += 1
    if checker.errors:
        raise AssertionError("LOCAL_LINK_FAILURE")
    return links


class SuccessorModelRegressions(unittest.TestCase):
    def _positive(self, name):
        count = evaluate(name)
        self.assertEqual(count, 11 if name == "seven_package" else 17)

    def _negative(self, name, case):
        import content_integrity
        mod = importlib.import_module(MODULES[name])
        index_path = mod.DIRECTORY / "index.json"
        schema_path = mod.DIRECTORY / "integration.schema.json"
        saved_read = mod.read
        if case == "index_drift":
            mutated = copy.deepcopy(mod.read(ROOT, index_path))
            mutated["counts"]["completedProgrammes"] = -1
            def override(root, path):
                return mutated if Path(path) == index_path else saved_read(root, path)
            context = patch.object(mod, "read", side_effect=override)
            expected = "INDEX_DRIFT"
        elif case == "publishable_escalation":
            mutated = copy.deepcopy(mod.model(ROOT))
            mutated["publishable"] = True
            def override(root, path):
                return mutated if Path(path) == index_path else saved_read(root, path)
            from contextlib import ExitStack
            with ExitStack() as stack:
                stack.enter_context(patch.object(mod, "model", return_value=mutated))
                stack.enter_context(patch.object(mod, "read", side_effect=override))
                with self.assertRaisesRegex(AssertionError, "AUTHORITY_BOUNDARY_CHANGED:publishable"):
                    evaluate(name)
            return
        elif case == "schema_incompatible":
            def override(root, path):
                if Path(path) == schema_path:
                    schema = copy.deepcopy(saved_read(root, path))
                    schema.setdefault("allOf", []).append({"properties": {"publishable": {"const": True}}})
                    return schema
                return saved_read(root, path)
            context = patch.object(mod, "read", side_effect=override)
            expected = "SCHEMA_INVALID"
        elif case == "reader_drift":
            saved_render = mod.render
            context = patch.object(mod, "render", side_effect=lambda value: saved_render(value) + "\nUNAUTHORIZED")
            expected = "READER_DRIFT"
        elif case == "out_of_scope_link":
            context = patch.object(content_integrity, "markdown_links", return_value=["../../../../../outside"])
            expected = "LOCAL_LINK_FAILURE"
        else:
            raise AssertionError("Unknown negative scenario")
        with context:
            with self.assertRaisesRegex(AssertionError, expected):
                evaluate(name)


def _pos(name):
    def test(self):
        self._positive(name)
    return test


def _neg(name, case):
    def test(self):
        self._negative(name, case)
    return test


for _name in MODULES:
    setattr(SuccessorModelRegressions, f"test_positive_{_name}", _pos(_name))
    for _case in CASES:
        setattr(SuccessorModelRegressions, f"test_negative_{_name}_{_case}", _neg(_name, _case))

if __name__ == "__main__":
    unittest.main()
