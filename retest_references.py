from src.evaluation.reference_evaluator import (
    evaluate_reference
)


QUESTION_IDS = [
    340,
    397,
    533,
    730,
    955
]


successful = 0

failed = 0


print("SQLTRUST AI - REFERENCE RETEST")
print("=" * 60)


for question_id in QUESTION_IDS:

    result = evaluate_reference(question_id)

    print("\nQuestion ID:", question_id)

    print("Status:", result["status"])

    if result["status"] == "SUCCESS":

        successful += 1

        print(
            "Returned rows:",
            result["row_count"]
        )

        print(
            "Execution time:",
            result["execution_time_seconds"],
            "seconds"
        )

    else:

        failed += 1

        print("Error:", result["error"])

    print("-" * 60)


print("\nRETEST SUMMARY")
print("=" * 60)

print("Total references:", len(QUESTION_IDS))

print("Successful:", successful)

print("Failed:", failed)