"""S7 Windows Six SQL reading links: fail-closed exact-row-only canonicalization."""
from __future__ import annotations

import copy
import importlib.util
from pathlib import Path, PureWindowsPath, PurePosixPath
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import verify_v5_s6_successor_integrations as gate

SAVED=ROOT/"content/integrations/six-package-sql-20261026/README.ko.md"

def simulated_windows(markdown,model):
    result=markdown
    for row in model["sqlSequence"]:
        path=row["path"]
        canonical=PurePosixPath(path).relative_to("content").as_posix()
        windows=str(PureWindowsPath(path).relative_to("content"))
        normal=f"| {row['order']} | [{row['titleKo']}](../../{canonical}) |"
        wrong=f"| {row['order']} | [{row['titleKo']}](../../{windows}) |"
        if result.count(normal)!=1:
            raise AssertionError("test fixture row missing")
        result=result.replace(normal,wrong,1)
    return result

class S7ReadingLinkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.saved=SAVED.read_text(encoding="utf-8")
        cls.model=gate.six.model(ROOT)
        cls.s7=gate.history.strict_json((ROOT/gate.S7_MANIFEST).read_bytes())

    def test_01_s7_provenance_contract(self):
        gate.check_s7_contract(self.s7)
        self.assertEqual(self.s7["normalizationScope"]["entries"],3)
        self.assertFalse(self.s7["expectedEvidence"]["publishable"])

    def test_02_linux_unchanged_canonical_text(self):
        output=gate.canonicalize_six_reading_rows(self.saved,self.model,native_path_class=PurePosixPath)
        self.assertEqual(output,self.saved)

    def test_03_simulated_windows_three_rows_are_only_changes(self):
        wrong=simulated_windows(self.saved,self.model)
        self.assertNotEqual(wrong,self.saved)
        self.assertEqual(gate.canonicalize_six_reading_rows(
            wrong,self.model,native_path_class=PureWindowsPath),self.saved)

    def test_04_current_platform_renderer_matches_persisted_document(self):
        actual=gate.six.render(self.model)
        canonical=gate.canonicalize_six_reading_rows(actual,self.model)
        self.assertEqual(canonical,self.saved)

    def test_05_other_markdown_drift_is_not_hidden(self):
        wrong=simulated_windows(self.saved,self.model)+"\nINVALID_EXTRAS\n"
        normalized=gate.canonicalize_six_reading_rows(
            wrong,self.model,native_path_class=PureWindowsPath)
        self.assertNotEqual(normalized,self.saved)
        self.assertIn("INVALID_EXTRAS",normalized)

    def test_06_missing_row_must_fail(self):
        wrong=simulated_windows(self.saved,self.model)
        row=self.model["sqlSequence"][0]
        native=str(PureWindowsPath(row["path"]).relative_to("content"))
        wrong=wrong.replace(f"| 1 | [{row['titleKo']}](../../{native}) |",
                            "| 1 | TAMPERED |",1)
        with self.assertRaisesRegex(ValueError,"S7_SQL_READING_ROW_MISSING_OR_AMBIGUOUS"):
            gate.canonicalize_six_reading_rows(
                wrong,self.model,native_path_class=PureWindowsPath)

    def test_07_duplicate_reading_row_must_fail(self):
        wrong=simulated_windows(self.saved,self.model)
        line=next(line for line in wrong.splitlines() if line.startswith("| 1 | "))
        wrong=wrong+"\n"+line+"\n"
        with self.assertRaisesRegex(ValueError,"S7_SQL_READING_ROW_MISSING_OR_AMBIGUOUS"):
            gate.canonicalize_six_reading_rows(
                wrong,self.model,native_path_class=PureWindowsPath)

    def test_08_extra_sql_sequence_row_rejected(self):
        model=copy.deepcopy(self.model)
        model["sqlSequence"].append(copy.deepcopy(model["sqlSequence"][-1]))
        with self.assertRaisesRegex(ValueError,"S7_THREE_SQL_READING_ROWS_REQUIRED"):
            gate.canonicalize_six_reading_rows(self.saved,model,native_path_class=PurePosixPath)

    def test_09_path_traversal_is_rejected(self):
        model=copy.deepcopy(self.model)
        model["sqlSequence"][0]["path"]="content/../secret.md"
        with self.assertRaisesRegex(ValueError,"UNSAFE_PATH"):
            gate.canonicalize_six_reading_rows(self.saved,model,native_path_class=PurePosixPath)

    def test_10_absolute_windows_path_is_rejected(self):
        model=copy.deepcopy(self.model)
        model["sqlSequence"][0]["path"]="C:\\secret.md"
        with self.assertRaisesRegex(ValueError,"UNSAFE_PATH"):
            gate.canonicalize_six_reading_rows(self.saved,model,native_path_class=PureWindowsPath)

    def test_11_title_mutation_fails_exact_row_assertion(self):
        model=copy.deepcopy(self.model)
        model["sqlSequence"][0]["titleKo"]="변조된 제목"
        with self.assertRaisesRegex(ValueError,"S7_SQL_READING_ROW_MISSING_OR_AMBIGUOUS"):
            gate.canonicalize_six_reading_rows(self.saved,model,native_path_class=PurePosixPath)

    def test_12_false_windows_pass_claim_rejected(self):
        model=copy.deepcopy(self.s7)
        model["expectedEvidence"]["windowsAtNewHead"]="PASS"
        with self.assertRaisesRegex(ValueError,"S7_FALSE_PASS_CLAIM"):
            gate.check_s7_contract(model)

    def test_13_historical_repin_claim_rejected(self):
        model=copy.deepcopy(self.s7)
        model["forbiddenWrites"]["historicalPins"]=1
        with self.assertRaisesRegex(ValueError,"S7_FORBIDDEN_WRITE_OR_APPROVAL"):
            gate.check_s7_contract(model)

    def test_14_extra_source_path_claim_rejected(self):
        model=copy.deepcopy(self.s7)
        model["changedPaths"].append("content/forged.md")
        with self.assertRaisesRegex(ValueError,"S7_CHANGED_FILE_SCOPE_DRIFT"):
            gate.check_s7_contract(model)

if __name__=="__main__":
    unittest.main()
