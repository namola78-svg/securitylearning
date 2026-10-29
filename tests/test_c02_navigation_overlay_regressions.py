"""Offline source-shape regressions for C02 navigation relation classification."""
import unittest

DOMAINS = {
    "usesConcept": {"block", "question", "flashcard", "practice"},
    "targetsObjective": {"block", "question", "flashcard", "practice"},
    "hasExplanation": {"question"},
}
RANGES = {
    "usesConcept": "concept",
    "targetsObjective": "objective",
    "hasExplanation": "explanation",
}


def classify(relation, nodes):
    source, predicate, target = (relation[k] for k in ("source", "predicate", "target"))
    errors = []
    if source not in nodes or target not in nodes:
        errors.append("DANGLING")
    if predicate not in DOMAINS:
        errors.append("UNSUPPORTED_RELATION")
    elif source in nodes and target in nodes:
        if nodes[source] not in DOMAINS[predicate] or nodes[target] != RANGES[predicate]:
            errors.append("WRONG_DIRECTION")
    return errors


class C02RelationClassificationTests(unittest.TestCase):
    def setUp(self):
        self.nodes = {"q": "question", "e": "explanation", "o": "objective"}

    def test_valid_question_explanation(self):
        self.assertEqual(classify({"source": "q", "predicate": "hasExplanation", "target": "e"}, self.nodes), [])

    def test_dangling_is_not_misclassified_as_unsupported(self):
        self.assertEqual(classify({"source": "q", "predicate": "hasExplanation", "target": "missing"}, self.nodes), ["DANGLING"])

    def test_unrecognized_predicate_is_rejected(self):
        self.assertEqual(classify({"source": "q", "predicate": "inventedPredicate", "target": "e"}, self.nodes), ["UNSUPPORTED_RELATION"])

    def test_wrong_direction_is_rejected(self):
        self.assertEqual(classify({"source": "e", "predicate": "hasExplanation", "target": "q"}, self.nodes), ["WRONG_DIRECTION"])


if __name__ == "__main__":
    unittest.main()
