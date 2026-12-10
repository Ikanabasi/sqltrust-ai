import json
import statistics

from pathlib import Path
from collections import Counter

import pandas as pd


ROOT = Path(__file__).resolve().parent

EXPERIMENT_DIR = (
    ROOT / "results" / "official_experiment"
)

OUTPUT_DIR = ROOT / "results" / "statistical_analysis"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def classify_error(candidate):

    validation = candidate.get("validation", {})

    execution = candidate.get("execution", {})

    if not candidate.get("sql"):
        return "GENERATION_FAILURE"

    if not validation.get("valid"):

        reason = str(
            validation.get("rejection_reason") or ""
        ).upper()

        if "SYNTAX" in reason:
            return "SYNTAX_ERROR"

        if "COLUMN" in reason:
            return "COLUMN_RESOLUTION_ERROR"

        if "TABLE" in reason:
            return "TABLE_RESOLUTION_ERROR"

        if "FUNCTION" in reason:
            return "FUNCTION_RESTRICTION"

        if "PROHIBITED" in reason:
            return "POLICY_REJECTION"

        return "OTHER_VALIDATION_ERROR"

    if execution.get("status") != "SUCCESS":

        error = str(
            execution.get("error") or ""
        ).lower()

        if "timeout" in error:
            return "EXECUTION_TIMEOUT"

        if "exceeds" in error and "rows" in error:
            return "RESULT_LIMIT_EXCEEDED"

        return "DATABASE_EXECUTION_ERROR"

    if candidate.get("correct") is True:
        return "CORRECT"

    if candidate.get("correct") is False:
        return "SEMANTIC_RESULT_MISMATCH"

    return "CORRECTNESS_NOT_EVALUATED"


def analyze_split(split):

    directory = (
        EXPERIMENT_DIR / split / "evaluation"
    )

    files = sorted(
        directory.glob("question_*.json")
    )

    expected = (
        100 if split == "development" else 200
    )

    if len(files) != expected:

        raise ValueError(
            f"Expected {expected} files, "
            f"found {len(files)}."
        )

    candidate_rows = []
    question_rows = []
    high_agreement_errors = []

    for path in files:

        with path.open(encoding="utf-8") as file:
            record = json.load(file)

        question_id = record["question_id"]

        candidates = record["candidates"]

        if len(candidates) != 5:
            raise ValueError(
                f"Invalid candidate count: {question_id}"
            )

        generation_times = []

        correct_count = 0
        execution_count = 0

        for candidate in candidates:

            execution = candidate.get(
                "execution", {}
            )

            category = classify_error(candidate)

            generation_time = candidate.get(
                "generation_time_seconds"
            )

            if isinstance(
                generation_time, (int, float)
            ):
                generation_times.append(
                    generation_time
                )

            if candidate.get("correct") is True:
                correct_count += 1

            if execution.get("status") == "SUCCESS":
                execution_count += 1

            candidate_rows.append({

                "split": split,

                "question_id": question_id,

                "db_id": record["db_id"],

                "difficulty": record.get("difficulty"),

                "candidate_id":
                    candidate["candidate_id"],

                "error_category": category,

                "sql": candidate.get("sql"),

                "validation_error":
                    candidate.get(
                        "validation", {}
                    ).get("rejection_reason"),

                "execution_error":
                    execution.get("error"),

                "generation_seconds":
                    generation_time,

                "validation_seconds":
                    candidate.get(
                        "validation", {}
                    ).get("validation_time_seconds"),

                "execution_seconds":
                    execution.get(
                        "execution_time_seconds"
                    )
            })

        agreement = record.get("agreement", {})

        agreement_score = agreement.get(
            "agreement_score", 0
        )

        question_rows.append({

            "split": split,

            "question_id": question_id,

            "db_id": record["db_id"],

            "difficulty": record.get("difficulty"),

            "agreement_score": agreement_score,

            "correct_candidates": correct_count,

            "successful_executions": execution_count,

            "generation_seconds": (
                sum(generation_times)
                if generation_times else None
            ),

            "recorded_generation_timings":
                len(generation_times)
        })

        # Identify incorrect answers accepted
        # even at unanimous agreement.

        for decision in record.get(
            "experimental_decisions", []
        ):

            if (

                decision.get("method") == "D"

                and decision.get("threshold") == 1.0

                and decision.get("decision")
                    == "ACCEPTED"

                and decision.get("correct") is False
            ):

                selected_id = decision[
                    "selected_candidate_id"
                ]

                selected = next(

                    c for c in candidates

                    if c["candidate_id"] == selected_id
                )

                reference = record.get(
                    "reference", {}
                )

                high_agreement_errors.append({

                    "split": split,

                    "question_id": question_id,

                    "db_id": record["db_id"],

                    "difficulty":
                        record.get("difficulty"),

                    "question": record["question"],

                    "agreement_score": agreement_score,

                    "selected_sql": selected.get("sql"),

                    "reference_sql":
                        reference.get("reference_sql"),

                    "predicted_answer_preview":
                        selected.get(
                            "execution", {}
                        ).get("rows", [])[:10],

                    "reference_answer_preview":
                        reference.get("rows", [])[:10]
                })

    return (
        candidate_rows,
        question_rows,
        high_agreement_errors
    )


def main():

    print("SQLTRUST AI - ERROR AND RUNTIME ANALYSIS")
    print("=" * 65)

    all_candidates = []
    all_questions = []
    all_errors = []

    for split in ("development", "evaluation"):

        candidates, questions, errors = (
            analyze_split(split)
        )

        all_candidates.extend(candidates)
        all_questions.extend(questions)
        all_errors.extend(errors)

    candidate_df = pd.DataFrame(all_candidates)

    question_df = pd.DataFrame(all_questions)

    candidate_df.to_csv(

        OUTPUT_DIR / "candidate_error_details.csv",

        index=False
    )

    question_df.to_csv(

        OUTPUT_DIR / "question_runtime.csv",

        index=False
    )

    error_summary = (

        candidate_df.groupby(
            ["split", "error_category"]
        )

        .size()

        .reset_index(name="count")
    )

    error_summary["percentage"] = (

        error_summary["count"]

        / error_summary.groupby("split")[
            "count"
        ].transform("sum")
    )

    error_summary.to_csv(

        OUTPUT_DIR / "error_summary.csv",

        index=False
    )

    with (
        OUTPUT_DIR / "high_agreement_errors.json"
    ).open("w", encoding="utf-8") as file:

        json.dump(
            all_errors,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\nCANDIDATE ERROR DISTRIBUTION")
    print("-" * 65)

    print(error_summary.to_string(index=False))

    heldout = candidate_df[
        candidate_df["split"] == "evaluation"
    ]

    heldout_questions = question_df[
        question_df["split"] == "evaluation"
    ]

    times = heldout[
        "generation_seconds"
    ].dropna().tolist()

    complete_times = heldout_questions[

        heldout_questions[
            "recorded_generation_timings"
        ] == 5

    ]["generation_seconds"].dropna().tolist()

    runtime = {

        "heldout_questions": len(heldout_questions),

        "heldout_candidates": len(heldout),

        "recorded_candidate_timings": len(times),

        "mean_candidate_seconds": (
            statistics.mean(times)
            if times else None
        ),

        "median_candidate_seconds": (
            statistics.median(times)
            if times else None
        ),

        "total_recorded_generation_hours": (
            sum(times) / 3600
            if times else None
        ),

        "questions_with_complete_timings":
            len(complete_times),

        "mean_question_generation_seconds": (
            statistics.mean(complete_times)
            if complete_times else None
        ),

        "unanimous_incorrect_development": sum(
            e["split"] == "development"
            for e in all_errors
        ),

        "unanimous_incorrect_heldout": sum(
            e["split"] == "evaluation"
            for e in all_errors
        )
    }

    with (
        OUTPUT_DIR / "runtime_summary.json"
    ).open("w", encoding="utf-8") as file:

        json.dump(runtime, file, indent=4)

    print("\nRUNTIME SUMMARY")
    print("-" * 65)

    for key, value in runtime.items():
        print(f"{key}: {value}")

    print("\nUNANIMOUS AGREEMENT ERRORS")
    print("-" * 65)

    for error in all_errors:

        print(
            f"\nQuestion: {error['question_id']}"
        )

        print("Split:", error["split"])

        print("Database:", error["db_id"])

        print("Question:", error["question"])

        print("Generated SQL:", error["selected_sql"])

        print("Reference SQL:", error["reference_sql"])

    print("\nAnalysis completed.")

    print("Saved results:", OUTPUT_DIR)


if __name__ == "__main__":
    main()