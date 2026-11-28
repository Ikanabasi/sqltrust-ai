import json

from pathlib import Path

from src.database.schema_extractor import (
    get_database_schema
)

from src.execution.query_executor import (
    execute_query
)

from src.execution.result_comparator import (
    normalize_value,
    result_fingerprint
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_DIR = PROJECT_ROOT / "results" / "validation"

OUTPUT_DIR = PROJECT_ROOT / "results" / "execution"

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)


def execute_candidates(record):

    schema = get_database_schema(
        record["db_id"]
    )

    candidates = []

    for candidate in record["candidates"]:

        candidate_id = candidate["candidate_id"]

        print(f"\nCANDIDATE {candidate_id}")
        print("-" * 50)

        print("SQL:", candidate.get("sql"))

        if not candidate["validation"]["valid"]:

            execution = {
                "status": "VALIDATION_REJECTED",
                "rows": [],
                "columns": [],
                "row_count": None,
                "fingerprint": None,
                "execution_time_seconds": 0,
                "error": candidate[
                    "validation"
                ]["rejection_reason"]
            }

        else:

            execution = execute_query(
                candidate["sql"],
                schema
            )

            if execution["status"] == "SUCCESS":

                execution["fingerprint"] = (
                    result_fingerprint(
                        execution["rows"],
                        len(execution["columns"])
                    )
                )

                execution["rows"] = [
                    [
                        normalize_value(value)
                        for value in row
                    ]
                    for row in execution["rows"]
                ]

            else:

                execution["fingerprint"] = None

        print("Status:", execution["status"])
        print("Row count:", execution["row_count"])

        fingerprint = execution.get("fingerprint")

        if fingerprint:

            print(
                "Fingerprint:",
                fingerprint[:16]
            )

        print(
            "Execution time:",
            execution["execution_time_seconds"],
            "seconds"
        )

        if execution.get("error"):

            print("Error:", execution["error"])

        candidates.append({
            **candidate,
            "execution": execution
        })

    return {
        **record,
        "candidates": candidates
    }


if __name__ == "__main__":

    input_file = INPUT_DIR / "question_1471.json"

    if not input_file.exists():

        raise FileNotFoundError(
            f"Validation file not found: {input_file}. "
            "Run candidate_validator first."
        )

    with input_file.open(
        encoding="utf-8"
    ) as file:

        record = json.load(file)

    print("SQLTRUST AI - CANDIDATE EXECUTION")
    print("=" * 50)

    print("Question:", record["question"])
    print("Database:", record["db_id"])

    result = execute_candidates(record)

    output_file = (
        OUTPUT_DIR
        / f"question_{record['question_id']}.json"
    )

    with output_file.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            result,
            file,
            indent=4,
            ensure_ascii=False
        )

    total = len(result["candidates"])

    successful = sum(
        candidate["execution"]["status"] == "SUCCESS"
        for candidate in result["candidates"]
    )

    print("\nEXECUTION SUMMARY")
    print("=" * 50)

    print("Total candidates:", total)
    print("Successful:", successful)
    print("Failed or rejected:", total - successful)

    if total:

        print(
            f"Execution success rate: "
            f"{successful / total:.2%}"
        )

    print("\nSaved results:", output_file)