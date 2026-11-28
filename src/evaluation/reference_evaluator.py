from src.database.benchmark_loader import (
    load_questions
)

from src.database.schema_extractor import (
    get_database_schema
)

from src.execution.query_executor import (
    execute_query
)

from src.execution.result_comparator import (
    result_fingerprint,
    normalize_value
)


def get_reference_question(question_id):

    for question in load_questions():

        if question["question_id"] == question_id:

            return question

    raise ValueError(
        f"Question not found: {question_id}"
    )


def evaluate_reference(question_id):

    question = get_reference_question(
        question_id
    )

    schema = get_database_schema(
        question["db_id"]
    )

    reference_sql = question["SQL"]

    execution = execute_query(
        reference_sql,
        schema
    )

    if execution["status"] != "SUCCESS":

        return {
            "question_id": question_id,
            "status": "REFERENCE_FAILED",
            "reference_sql": reference_sql,
            "fingerprint": None,
            "rows": [],
            "error": execution.get("error")
        }

    fingerprint = result_fingerprint(
        execution["rows"],
        len(execution["columns"])
    )

    return {
        "question_id": question_id,

        "status": "SUCCESS",

        "reference_sql": reference_sql,

        "fingerprint": fingerprint,

        "columns": execution["columns"],

        "rows": [
            [
                normalize_value(value)
                for value in row
            ]
            for row in execution["rows"]
        ],

        "row_count": execution["row_count"],

        "execution_time_seconds": execution[
            "execution_time_seconds"
        ],

        "error": None
    }


if __name__ == "__main__":

    result = evaluate_reference(1471)

    print("SQLTRUST AI - REFERENCE EVALUATION")
    print("=" * 60)

    print("Question ID:", result["question_id"])

    print("\nREFERENCE SQL:")
    print(result["reference_sql"])

    print("\nEXECUTION STATUS:")
    print(result["status"])

    print("\nREFERENCE ANSWER:")
    print(result["rows"])

    print("\nFINGERPRINT:")
    print(result["fingerprint"])

    print("\nERROR:")
    print(result["error"])