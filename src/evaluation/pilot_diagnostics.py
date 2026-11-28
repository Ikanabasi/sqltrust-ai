import json

from pathlib import Path
from collections import Counter


PROJECT_ROOT = Path(__file__).resolve().parents[2]

RESULTS_DIR = (
    PROJECT_ROOT / "results" / "pilot_evaluation"
)


def run_diagnostics():

    files = sorted(
        RESULTS_DIR.glob("question_*.json")
    )

    rejected_functions = Counter()

    rejection_reasons = Counter()

    execution_errors = Counter()

    reference_failures = []

    print("SQLTRUST AI - PILOT DIAGNOSTICS")
    print("=" * 65)

    for path in files:

        with path.open(
            encoding="utf-8"
        ) as file:

            record = json.load(file)

        question_id = record["question_id"]

        reference = record.get("reference", {})

        if reference.get("status") != "SUCCESS":

            reference_failures.append({
                "question_id": question_id,
                "database": record["db_id"],
                "sql": reference.get("reference_sql"),
                "error": reference.get("error")
            })

        for candidate in record["candidates"]:

            validation = candidate.get(
                "validation", {}
            )

            execution = candidate.get(
                "execution", {}
            )

            if not validation.get("valid"):

                reason = (
                    validation.get("rejection_reason")
                    or "UNKNOWN"
                )

                rejection_reasons[reason] += 1

                if reason.startswith(
                    "FUNCTION_NOT_ALLOWED:"
                ):

                    function = reason.split(
                        ":", 1
                    )[1].strip()

                    rejected_functions[function] += 1

            elif execution.get("status") != "SUCCESS":

                error = (
                    execution.get("error")
                    or execution.get("status")
                    or "UNKNOWN"
                )

                execution_errors[error] += 1

    print("\n1. REJECTED SQL FUNCTIONS")
    print("-" * 65)

    for function, count in (
        rejected_functions.most_common()
    ):

        print(f"{function}: {count}")

    print("\n2. ALL VALIDATION REJECTION REASONS")
    print("-" * 65)

    for reason, count in (
        rejection_reasons.most_common()
    ):

        print(f"\nCount: {count}")
        print(f"Reason: {reason}")

    print("\n3. REFERENCE QUERY FAILURES")
    print("-" * 65)

    for failure in reference_failures:

        print(
            "\nQuestion ID:",
            failure["question_id"]
        )

        print(
            "Database:",
            failure["database"]
        )

        print(
            "Reference SQL:",
            failure["sql"]
        )

        print(
            "Error:",
            failure["error"]
        )

    print("\n4. EXECUTION ERRORS")
    print("-" * 65)

    for error, count in (
        execution_errors.most_common()
    ):

        print(f"\nCount: {count}")
        print(f"Error: {error}")

    print("\nDIAGNOSTICS COMPLETED")


if __name__ == "__main__":

    run_diagnostics()