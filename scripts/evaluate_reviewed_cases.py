"""Score workbench outputs against reviewer-labeled synthetic JSONL cases."""
import argparse
import json
from pathlib import Path


def evaluate(rows: list[dict]) -> dict[str, float | int]:
    if not rows:
        raise ValueError("At least one reviewer-labeled synthetic case is required")
    totals = {"evidence": 0, "policy": 0, "disposition": 0}
    ids = set()
    for row in rows:
        case_id = row["case_id"]
        if case_id in ids or row.get("synthetic") is not True or not row.get("reviewed_by"):
            raise ValueError(f"Duplicate, non-synthetic, or unreviewed case: {case_id}")
        ids.add(case_id)
        expected, actual = row["expected"], row["actual"]
        expected_facts, actual_facts = expected["fields"], actual.get("fields", {})
        if not expected_facts:
            raise ValueError(f"Expected fields are empty for {case_id}")
        totals["evidence"] += all(key in actual_facts and actual_facts[key] == value
                                  for key, value in expected_facts.items())
        totals["policy"] += {tuple(ref) for ref in expected["policy_versions"]} == {
            tuple(ref) for ref in actual.get("policy_versions", [])
        }
        totals["disposition"] += expected["disposition"] == actual.get("disposition")
    return {"cases": len(rows), **{metric: count / len(rows) for metric, count in totals.items()}}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reviewed_cases", type=Path)
    parser.add_argument("--minimum-cases", type=int, default=1)
    parser.add_argument("--minimum-score", type=float, default=0.95)
    args = parser.parse_args()
    with args.reviewed_cases.open(encoding="utf-8") as source:
        scores = evaluate([json.loads(line) for line in source if line.strip()])
    print(json.dumps(scores, indent=2))
    if scores["cases"] < args.minimum_cases or any(
        scores[metric] < args.minimum_score for metric in ("evidence", "policy", "disposition")
    ):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
