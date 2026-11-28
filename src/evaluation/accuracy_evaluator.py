import json

from pathlib import Path

from src.evaluation.reference_evaluator import (
    evaluate_reference
)

from src.evaluation.benchmark_comparator import (
    benchmark_match
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

AGREEMENT_DIR = (
    PROJECT_ROOT / "results" / "agreement"
)

EVALUATION_DIR = (
    PROJECT_ROOT / "results" / "evaluation"
)

EVALUATION_DIR.mkdir(
    parents=True,
    exist_ok=True
)


def evaluate_candidates(record, reference):

    if reference["status"] != "SUCCESS":

        raise ValueError(
            "Reference execution failed: "
            + str(reference.get("error"))
        )

    evaluated = []

    for candidate in record["candidates"]:

        execution = candidate["execution"]

        if execution["status"] != "SUCCESS":

            correct = False

        else:

            correct = benchmark_match(
            execution["rows"],
            reference["rows"]
        )

        evaluated.append({
            **candidate,
            "correct": correct
        })

    return evaluated


if __name__ == "__main__":

    question_id = 1471

    input_file = (
        AGREEMENT_DIR
        / f"question_{question_id}.json"
    )

    with input_file.open(
        encoding="utf-8"
    ) as file:

        record = json.load(file)

    reference = evaluate_reference(question_id)

    candidates = evaluate_candidates(
        record,
        reference
    )

    print("SQLTRUST AI - ACCURACY EVALUATION")
    print("=" * 60)

    print("Question:", record["question"])

    print("\nReference answer:")
    print(reference["rows"])

    print("\nCANDIDATE CORRECTNESS")
    print("-" * 60)

    for candidate in candidates:

        print(
            f"Candidate {candidate['candidate_id']}:",
            "CORRECT"
            if candidate["correct"]
            else "INCORRECT"
        )

    decisions = []

    for decision in record["threshold_decisions"]:

        correct = None

        if decision["decision"] == "ACCEPTED":

            selected = next(
                candidate
                for candidate in candidates
                if candidate["candidate_id"]
                == decision["selected_candidate_id"]
            )

            correct = selected["correct"]

        decisions.append({
            **decision,
            "correct": correct
        })

    print("\nTHRESHOLD EVALUATION")
    print("-" * 60)

    for decision in decisions:

        print(
            f"{decision['threshold']:.0%} | "
            f"{decision['decision']} | "
            f"Correct: {decision['correct']}"
        )

    result = {
        **record,
        "reference": reference,
        "candidates": candidates,
        "threshold_decisions": decisions
    }

    output_file = (
        EVALUATION_DIR
        / f"question_{question_id}.json"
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

    print("\nSaved results:", output_file)