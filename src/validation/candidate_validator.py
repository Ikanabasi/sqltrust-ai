import json
from pathlib import Path

from src.database.schema_extractor import (
    get_database_schema
)

from src.validation.validator import (
    validate_sql
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

CANDIDATE_DIR = (
    PROJECT_ROOT / "results" / "candidates"
)

VALIDATION_DIR = (
    PROJECT_ROOT / "results" / "validation"
)

VALIDATION_DIR.mkdir(
    parents=True,
    exist_ok=True
)


def validate_candidates(record):

    schema = get_database_schema(
        record["db_id"]
    )

    results = []

    for candidate in record["candidates"]:

        print(
            f"\nCANDIDATE "
            f"{candidate['candidate_id']}"
        )

        print("-" * 50)

        print(candidate.get("sql"))

        validation = validate_sql(
            candidate.get("sql"),
            schema
        )

        result = {
            **candidate,
            "validation": validation
        }

        results.append(result)

        for check, status in (
            validation["checks"].items()
        ):

            print(
                f"{check.upper():10}: "
                f"{status}"
            )

        print(
            "Decision:",
            "PASSED"
            if validation["valid"]
            else "REJECTED"
        )

        if not validation["valid"]:

            print(
                "Reason:",
                validation["rejection_reason"]
            )

    return {
        **record,
        "candidates": results
    }


def save_validation_results(record):

    output_file = (
        VALIDATION_DIR
        / f"question_{record['question_id']}.json"
    )

    with output_file.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            record,
            file,
            indent=4,
            ensure_ascii=False
        )

    print(f"\nSaved results: {output_file}")


if __name__ == "__main__":

    input_file = (
        CANDIDATE_DIR
        / "question_1471.json"
    )

    with input_file.open(
        encoding="utf-8"
    ) as file:

        record = json.load(file)

    print("SQLTRUST AI - CANDIDATE VALIDATION")
    print("=" * 50)

    print("Question:", record["question"])
    print("Database:", record["db_id"])

    result = validate_candidates(record)

    save_validation_results(result)

    total = len(result["candidates"])

    passed = sum(
        candidate["validation"]["valid"]
        for candidate in result["candidates"]
    )

    print("\nVALIDATION SUMMARY")
    print("=" * 50)

    print(f"Total candidates: {total}")
    print(f"Passed: {passed}")
    print(f"Rejected: {total - passed}")

    print(
        f"Validation pass rate: "
        f"{passed / total:.2%}"
    )