"""Run the synthetic C11 exercise in an isolated in-memory SQLite database.

Reads only adjacent source/fixture files and prints a receipt. No app imports,
external connections, file databases, migrations, or learner evidence writes.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import platform
import sqlite3

ROOT = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run():
    sample = json.loads((ROOT / "sample-data.json").read_text(encoding="utf-8"))
    rows = sample["rows"]
    assert sample["columns"] == ["회원ID", "회원명", "개설반ID", "과정ID", "과정명", "신청상태"]
    assert len(rows) == 4 and all(len(r) == 6 for r in rows)
    schema = (ROOT / "schema.fragment.sql").read_text(encoding="utf-8")
    # This is the original SELECT fragment, not an independently rewritten join.
    select = schema[schema.index("SELECT m.member_id"):]
    checks = []

    def check(name, condition):
        assert condition, name
        checks.append({"name": name, "passed": True})

    with sqlite3.connect(":memory:") as db:
        db.executescript(schema)
        check("foreign_keys_enabled", db.execute("PRAGMA foreign_keys").fetchone() == (1,))
        # Decompose this supplied synthetic sample. Domain-wide dependencies are
        # teaching assumptions from the lesson, not inferred from four rows.
        members = {(r[0], r[1]) for r in rows}
        courses = {(r[3], r[4]) for r in rows}
        offerings = {(r[2], r[3]) for r in rows}
        db.executemany("INSERT INTO member VALUES (?, ?)", sorted(members))
        db.executemany("INSERT INTO course VALUES (?, ?)", sorted(courses))
        db.executemany("INSERT INTO offering VALUES (?, ?)", sorted(offerings))
        db.executemany("INSERT INTO enrollment VALUES (?, ?, ?)", [(r[0], r[2], r[5]) for r in rows])
        db.commit()
        restored = sorted(map(list, db.execute(select).fetchall()))
        check("sample_join_restores_all_four_rows_and_six_values", restored == sorted(rows))
        tables = ("member", "course", "offering", "enrollment")

        def state():
            return {t: sorted(db.execute("SELECT * FROM " + t).fetchall()) for t in tables}

        baseline = state()
        negatives = [
            ("duplicate_enrollment_rejected", "INSERT INTO enrollment VALUES (?, ?, ?)", ("M1", "O1", "신청"), "SQLITE_CONSTRAINT_PRIMARYKEY"),
            ("unknown_member_rejected", "INSERT INTO enrollment VALUES (?, ?, ?)", ("M404", "O1", "신청"), "SQLITE_CONSTRAINT_FOREIGNKEY"),
            ("unknown_offering_rejected", "INSERT INTO enrollment VALUES (?, ?, ?)", ("M1", "O404", "신청"), "SQLITE_CONSTRAINT_FOREIGNKEY"),
            ("unknown_course_rejected", "INSERT INTO offering VALUES (?, ?)", ("O404", "C404"), "SQLITE_CONSTRAINT_FOREIGNKEY"),
            ("null_member_rejected", "INSERT INTO enrollment VALUES (?, ?, ?)", (None, "O1", "신청"), "SQLITE_CONSTRAINT_NOTNULL"),
            ("null_offering_rejected", "INSERT INTO enrollment VALUES (?, ?, ?)", ("M1", None, "신청"), "SQLITE_CONSTRAINT_NOTNULL"),
            ("null_status_rejected", "INSERT INTO enrollment VALUES (?, ?, ?)", ("M2", "O2", None), "SQLITE_CONSTRAINT_NOTNULL"),
            ("invalid_status_rejected", "INSERT INTO enrollment VALUES (?, ?, ?)", ("M2", "O2", "미확인"), "SQLITE_CONSTRAINT_CHECK"),
        ]
        for name, sql, params, expected_error in negatives:
            db.execute("SAVEPOINT exercise_case")
            observed_error = None
            try:
                db.execute(sql, params)
            except sqlite3.IntegrityError as error:
                observed_error = error.sqlite_errorname
            finally:
                db.execute("ROLLBACK TO exercise_case")
                db.execute("RELEASE exercise_case")
            check(name, observed_error == expected_error and state() == baseline)
            checks[-1].update(expectedError=expected_error, observedError=observed_error)
        db.execute("SAVEPOINT homonym_case")
        db.execute("INSERT INTO member VALUES (?, ?)", ("M3", "민"))
        check("homonym_with_distinct_member_id_is_allowed", db.execute("SELECT count(*) FROM member WHERE member_name = ?", ("민",)).fetchone() == (2,))
        db.execute("ROLLBACK TO homonym_case")
        db.execute("RELEASE homonym_case")
        db.execute("SAVEPOINT update_case")
        db.execute("UPDATE course SET course_title = ? WHERE course_id = ?", ("SQL 입문 개정", "C1"))
        updated = sorted(map(list, db.execute(select).fetchall()))
        expected_updated = sorted([r[:4] + ["SQL 입문 개정" if r[3] == "C1" else r[4]] + r[5:] for r in rows])
        check("one_course_update_reflected_in_three_joined_rows", updated == expected_updated and sum(r[4] == "SQL 입문 개정" for r in updated) == 3)
        db.execute("ROLLBACK TO update_case")
        db.execute("RELEASE update_case")
        check("all_sample_data_preserved_after_checks", state() == baseline)
        check("foreign_key_check_has_no_violations", db.execute("PRAGMA foreign_key_check").fetchall() == [])
    return {
        "format": "securitylearning.editorial-example-execution-receipt",
        "formatRevision": 1,
        "status": "PASSED",
        "executedAt": datetime.now(timezone.utc).isoformat(),
        "pythonVersion": platform.python_version(),
        "sqliteVersion": sqlite3.sqlite_version,
        "scope": "C11_SYNTHETIC_SQLITE_MEMORY_SAMPLE_ONLY",
        "connection": ":memory:",
        "inputFilesSha256": {name: sha(ROOT / name) for name in ("schema.fragment.sql", "sample-data.json", "verify_worked_examples.py")},
        "checks": checks,
        "checkCount": len(checks),
        "negativeConstraintCases": len(negatives),
        "restoredSampleRows": restored,
        "rowOrderMeaning": "Python-sorted comparison only; unsorted SQL output order is not asserted",
        "currentExecutionDistinctFromInheritedRecord": True,
        "notExecuted": ["C01_LATENCY_ARITHMETIC", "POSTGRESQL", "PRODUCTION_DB", "PRODUCT_SECURITY", "PERFORMANCE", "CONCURRENCY"],
        "limits": ["Sample reconstruction and constraint checks are not a general normalization proof", "No official mapping, expert, rights or operational approval"],
        "publicationDecision": "HOLD",
        "publishable": False,
    }


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=2))
