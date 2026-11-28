import json

from collections import Counter
from pathlib import Path

from src.validation.candidate_validator import (
    validate_candidates
)

from src.execution.candidate_executor import (
    execute_candidates
)

from src.agreement.agreement_pipeline import (
    analyze_agreement
)

from src.evaluation.reference_evaluator import (
    evaluate_reference
)

from src.evaluation.accuracy_evaluator import (
    evaluate_candidates
)

from src.evaluation.metrics import (
    calculate_metrics
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

PILOT_DIR = PROJECT_ROOT / "results" / "pilot"

OUTPUT_DIR = (
    PROJECT_ROOT
    / "results"
    / "pilot_evaluation"
)

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)


def evaluate_pilot_question(record):

    # Step 1: Validate generated SQL

    validated = validate_candidates(record)

    # Step 2: Execute validated SQL

    executed = execute_candidates(validated)

    # Step 3: Calculate agreement

    agreement = analyze_agreement(executed)

    # Step 4: Execute reference SQL

    reference = evaluate_reference(
        record["question_id"]
    )

    if reference["status"] != "SUCCESS":

        return {
            **agreement,
            "reference": reference,
            "evaluation_status": "REFERENCE_FAILED"
        }

    # Step 5: Evaluate candidate correctness

    candidates = evaluate_candidates(
        agreement,
        reference
    )

    candidate_lookup = {
        candidate["candidate_id"]: candidate
        for candidate in candidates
    }

    # Step 6: Evaluate threshold decisions

    decisions = []

    for decision in agreement["threshold_decisions"]:

        correct = None

        if decision["decision"] == "ACCEPTED":

            candidate_id = decision[
                "selected_candidate_id"
            ]

            correct = candidate_lookup[
                candidate_id
            ]["correct"]

        decisions.append({
            **decision,
            "correct": correct
        })

    return {
        **agreement,
        "reference": reference,
        "candidates": candidates,
        "threshold_decisions": decisions,
        "evaluation_status": "SUCCESS"
    }


def run_pilot_evaluation():

    files = sorted(
        PILOT_DIR.glob("question_*.json")
    )

    if not files:

        raise FileNotFoundError(
            "No cached pilot candidates found."
        )

    results = []

    rejection_reasons = Counter()

    for index, path in enumerate(files, start=1):

        print(
            f"\nEVALUATING QUESTION "
            f"{index}/{len(files)}"
        )

        print("=" * 60)

        with path.open(
            encoding="utf-8"
        ) as file:

            record = json.load(file)

        print("Question:", record["question"])

        result = evaluate_pilot_question(record)

        output_file = OUTPUT_DIR / path.name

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

        results.append(result)

        for candidate in result["candidates"]:

            validation = candidate["validation"]

            if not validation["valid"]:

                reason = validation[
                    "rejection_reason"
                ]

                category = (
                    reason.split(":")[0]
                    if reason else "UNKNOWN"
                )

                rejection_reasons[category] += 1

    # Only questions with executable references
    # can be scored for correctness.

    evaluable = [
        result
        for result in results
        if result["evaluation_status"] == "SUCCESS"
    ]

    all_candidates = [
        candidate
        for result in results
        for candidate in result["candidates"]
    ]

    validation_passed = sum(
        candidate["validation"]["valid"]
        for candidate in all_candidates
    )

    execution_successful = sum(
        candidate["execution"]["status"] == "SUCCESS"
        for candidate in all_candidates
    )

    correct_candidates = sum(
        candidate.get("correct") is True
        for candidate in all_candidates
    )

    summary = {
        "pilot_questions": len(results),

        "evaluable_questions": len(evaluable),

        "reference_failures": (
            len(results) - len(evaluable)
        ),

        "total_candidates": len(all_candidates),

        "validation_passed": validation_passed,

        "execution_successful": execution_successful,

        "correct_candidates": correct_candidates,

        "rejection_reasons": dict(
            rejection_reasons
        ),

        "threshold_metrics": {}
    }

    # Calculate accuracy, coverage and yield
    # for each abstention threshold.

    for threshold in (0.4, 0.6, 0.8, 1.0):

        decisions = [
            decision
            for result in evaluable
            for decision in result["threshold_decisions"]
            if decision["threshold"] == threshold
        ]

        summary["threshold_metrics"][
            str(threshold)
        ] = calculate_metrics(decisions)

    print("\nPILOT EVALUATION SUMMARY")
    print("=" * 60)

    for key, value in summary.items():

        if key != "threshold_metrics":

            print(f"{key}: {value}")

    print("\nTHRESHOLD PERFORMANCE")
    print("=" * 60)

    for threshold, metrics in (
        summary["threshold_metrics"].items()
    ):

        print(
            f"\nThreshold: "
            f"{float(threshold):.0%}"
        )

        for key, value in metrics.items():

            if key in (
                "accuracy",
                "coverage",
                "correct_answer_yield"
            ):

                display = (
                    f"{value:.2%}"
                    if value is not None
                    else "N/A"
                )

            else:

                display = value

            print(f"{key}: {display}")

    summary_file = OUTPUT_DIR / "summary.json"

    with summary_file.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            summary,
            file,
            indent=4
        )

    print("\nSaved summary:", summary_file)


if __name__ == "__main__":

    run_pilot_evaluation()