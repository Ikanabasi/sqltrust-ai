import json

from pathlib import Path
from collections import Counter


PROJECT_ROOT = Path(__file__).resolve().parent

RESULTS_DIR = (
    PROJECT_ROOT
    / "results"
    / "official_experiment"
    / "development"
    / "evaluation"
)


def diagnose_references():

    files = sorted(
        RESULTS_DIR.glob("question_*.json")
    )

    failures = []

    reasons = Counter()

    print("SQLTRUST AI - REFERENCE DIAGNOSTICS")
    print("=" * 65)

    for path in files:

        with path.open(
            encoding="utf-8"
        ) as file:

            record = json.load(file)

        reference = record.get("reference", {})

        if reference.get("status") == "SUCCESS":

            continue

        error = (
            reference.get("error")
            or "UNKNOWN"
        )

        failure = {
            "question_id": record["question_id"],
            "database": record["db_id"],
            "question": record["question"],
            "reference_sql": reference.get(
                "reference_sql"
            ),
            "error": error
        }

        failures.append(failure)

        reasons[error.split(":")[0]] += 1

        print("\nQuestion ID:", failure["question_id"])
        print("Database:", failure["database"])
        print("Question:", failure["question"])

        print("\nReference SQL:")
        print(failure["reference_sql"])

        print("\nFailure reason:")
        print(error)

        print("-" * 65)

    print("\nREFERENCE FAILURE SUMMARY")
    print("=" * 65)

    print("Total questions:", len(files))
    print("Reference failures:", len(failures))

    for reason, count in reasons.items():

        print(f"{reason}: {count}")

    output_file = (
        RESULTS_DIR.parent
        / "reference_diagnostics.json"
    )

    with output_file.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            failures,
            file,
            indent=4
        )

    print("\nSaved diagnostics:", output_file)


if __name__ == "__main__":

    diagnose_references()