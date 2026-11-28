"""Calculate the existing C01 synthetic teaching example; no measurements.

Reads one adjacent fixture, prints one receipt, and does not contact systems,
generate load, read operational logs, or approve the proposed targets.
"""
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
from decimal import Decimal, ROUND_CEILING
from fractions import Fraction
import hashlib
import json
import platform

ROOT = Path(__file__).resolve().parent


def run():
    fixture = json.loads((ROOT / "synthetic-data.json").read_text(encoding="utf-8"))
    values = sorted(fixture["successfulLatenciesMs"])
    failures = fixture["failureCount"]
    if values != [100] * 17 + [200, 250, 900] or failures != 1:
        raise RuntimeError("Fixture differs from the stated teaching prose")
    if any(value is not None for value in fixture["actualConditions"].values()):
        raise RuntimeError("Actual measurement fields must remain unknown")
    count = len(values)
    total = count + failures
    mean = Decimal(sum(values)) / count
    rank = int((Decimal(fixture["percentile"]) * count).to_integral_value(rounding=ROUND_CEILING))
    p95 = values[rank - 1]
    maximum = max(values)
    error_fraction = Fraction(failures, total)
    error_percent = Decimal(failures) * 100 / total
    thresholds = fixture["proposedThresholds"]
    latency_goal = p95 <= thresholds["successP95MaxMs"]
    error_goal = error_percent <= Decimal(thresholds["errorRateMaxPercent"])
    checks = [
        {"name": "success_mean", "passed": count == 20 and sum(values) == 3050 and mean == Decimal("152.5")},
        {"name": "nearest_rank_p95", "passed": rank == 19 and p95 == 250},
        {"name": "maximum_success_latency", "passed": maximum == 900},
        {"name": "failure_over_all_attempts", "passed": total == 21 and error_fraction == Fraction(1, 21)},
        {"name": "proposed_goals_evaluated_separately", "passed": latency_goal is True and error_goal is False},
    ]
    if not all(item["passed"] for item in checks):
        raise RuntimeError("Synthetic calculation differs from the source expectations")
    return {
        "format": "securitylearning.editorial-example-execution-receipt",
        "formatRevision": 1,
        "status": "PASSED",
        "executedAt": datetime.now(ZoneInfo("Asia/Seoul")).isoformat(),
        "pythonVersion": platform.python_version(),
        "scope": "C01_SYNTHETIC_ARITHMETIC_ONLY_NOT_SYSTEM_MEASUREMENT",
        "successfulCount": count,
        "failureCount": failures,
        "attemptCount": total,
        "successMeanMs": str(mean),
        "percentileMethod": fixture["percentileMethod"],
        "p95Rank": rank,
        "successP95Ms": p95,
        "maximumSuccessMs": maximum,
        "errorFraction": str(error_fraction),
        "errorPercentDecimal": str(error_percent),
        "errorPercentTwoDecimals": str(error_percent.quantize(Decimal("0.01"))),
        "sampleVsProposedGoals": {"latencyGoalMetInSyntheticSample": latency_goal, "errorGoalMetInSyntheticSample": error_goal},
        "checks": checks,
        "checkCount": len(checks),
        "inputFilesSha256": {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
                             for name in ("synthetic-data.json", "verify_synthetic_statistics.py")},
        "actualSystemMeasured": False,
        "bottleneckIdentified": False,
        "operationalTargetApproval": False,
        "notExecuted": ["REAL_LOG_ANALYSIS", "LOAD_GENERATION", "DATABASE_MEASUREMENT", "TUNING", "PRODUCT_TESTS"],
        "limits": ["Synthetic inputs transcribed from existing original prose", "Proposed future conditions do not describe an observed environment",
                   "No general C01 evidence, official mapping, expert, rights or publication approval"],
        "publicationDecision": "HOLD",
        "publishable": False,
    }


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=2))
