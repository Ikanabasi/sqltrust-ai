import argparse
import json
import time
import hashlib

from pathlib import Path

import pandas as pd

from src.generation.candidate_generator import (
    generate_candidates
)

from src.evaluation.pilot_evaluator import (
    evaluate_pilot_question
)

from src.database.schema_extractor import (
    get_database_schema
)

from src.execution.query_executor import (
    execute_query
)

from src.execution.result_comparator import (
    normalize_value
)

from src.evaluation.benchmark_comparator import (
    benchmark_match
)

from src.evaluation.selection_methods import (
    condition_a,
    condition_b,
    condition_c,
    condition_d
)

from src.evaluation.metrics import (
    calculate_metrics
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

SPLIT_DIR = PROJECT_ROOT / "data" / "splits"

EXPERIMENT_DIR = (
    PROJECT_ROOT / "results" / "official_experiment"
)

THRESHOLDS = [0.4, 0.6, 0.8, 1.0]

EXPECTED_MODEL = "qwen2.5-coder:3b"


def save_json(path, data):

    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    temp_path = path.with_suffix(".tmp")

    with temp_path.open(
        "w", encoding="utf-8"
    ) as file:

        json.dump(
            data,
            file,
            indent=4,
            ensure_ascii=False
        )

    temp_path.replace(path)


def load_json(path):

    with path.open(
        encoding="utf-8"
    ) as file:

        return json.load(file)


def evaluate_baseline(record):

    first_candidate = next(
        candidate
        for candidate in record["candidates"]
        if candidate["candidate_id"] == 1
    )

    schema = get_database_schema(
        record["db_id"]
    )

    execution = execute_query(
        first_candidate.get("sql"),
        schema,
        validation_mode="baseline"
    )

    correct = False

    if execution["status"] == "SUCCESS":

        execution["rows"] = [
            [
                normalize_value(value)
                for value in row
            ]
            for row in execution["rows"]
        ]

        correct = benchmark_match(
            execution["rows"],
            record["reference"]["rows"]
        )

    first_candidate["baseline_execution"] = execution

    first_candidate["baseline_correct"] = correct

    return first_candidate


def evaluate_conditions(record):

    if record["evaluation_status"] != "SUCCESS":

        return record

    first_candidate = evaluate_baseline(record)

    candidates = record["candidates"]

    decisions = [
        condition_a(first_candidate),
        condition_b(candidates),
        condition_c(candidates)
    ]

    for threshold in THRESHOLDS:

        decisions.append(
            condition_d(
                candidates,
                threshold
            )
        )

    record["experimental_decisions"] = decisions

    return record


def load_or_generate(question, candidate_dir):

    question_id = question["question_id"]

    cache_file = (
        candidate_dir
        / f"question_{question_id}.json"
    )

    if cache_file.exists():

        print("Using cached SQL candidates.")

        result = load_json(cache_file)

    else:

        result = generate_candidates(question)

        save_json(cache_file, result)

    if len(result["candidates"]) != 5:

        raise ValueError(
            "Expected exactly five candidates."
        )

    for candidate in result["candidates"]:

        model = candidate.get("model")

        if model and model != EXPECTED_MODEL:

            raise ValueError(
                f"Unexpected cached model: {model}"
            )

    return result


def summarize_results(results, split):

    summary = {
        "split": split,
        "processed_questions": len(results),
        "evaluable_questions": 0,
        "reference_failures": 0,
        "conditions": {}
    }

    evaluable = [
        result
        for result in results
        if result["evaluation_status"] == "SUCCESS"
    ]

    summary["evaluable_questions"] = len(evaluable)

    summary["reference_failures"] = (
        len(results) - len(evaluable)
    )

    condition_groups = {
        "A": [],
        "B": [],
        "C": [],
        "D_40": [],
        "D_60": [],
        "D_80": [],
        "D_100": []
    }

    for result in evaluable:

        for decision in result["experimental_decisions"]:

            method = decision["method"]

            if method == "D":

                threshold = int(
                    decision["threshold"] * 100
                )

                method = f"D_{threshold}"

            condition_groups[method].append(decision)

    for method, decisions in condition_groups.items():

        summary["conditions"][method] = (
            calculate_metrics(decisions)
        )

    return summary


def export_csv(results, output_dir):

    rows = []

    for result in results:

        if result["evaluation_status"] != "SUCCESS":

            continue

        for decision in result["experimental_decisions"]:

            rows.append({
                "question_id": result["question_id"],

                "db_id": result["db_id"],

                "difficulty": result.get(
                    "difficulty"
                ),

                "method": decision["method"],

                "threshold": decision.get(
                    "threshold"
                ),

                "agreement_score": result[
                    "agreement"
                ]["agreement_score"],

                "decision": decision["decision"],

                "correct": decision["correct"],

                "selected_candidate_id": decision.get(
                    "selected_candidate_id"
                ),

                "reason": decision["reason"]
            })

    dataframe = pd.DataFrame(rows)

    dataframe.to_csv(
        output_dir / "question_results.csv",
        index=False
    )


def run_experiment(split, limit=None):

    questions = load_json(
        SPLIT_DIR / f"{split}.json"
    )

    if limit is not None:

        questions = questions[:limit]

    output_dir = EXPERIMENT_DIR / split

    candidate_dir = output_dir / "candidates"

    evaluation_dir = output_dir / "evaluation"

    candidate_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    evaluation_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    # Protect cached results against changes
    # to source code, configuration or dataset.

    digest = hashlib.sha256()

    for path in sorted(
        (PROJECT_ROOT / "src").rglob("*.py")
    ):

        digest.update(
            str(path.relative_to(
                PROJECT_ROOT
            )).encode()
        )

        digest.update(path.read_bytes())

    digest.update(
        (PROJECT_ROOT / "config.yaml").read_bytes()
    )

    digest.update(
        (SPLIT_DIR / f"{split}.json").read_bytes()
    )

    manifest = {
        "split": split,
        "model": EXPECTED_MODEL,
        "configuration_hash": digest.hexdigest()
    }

    manifest_file = output_dir / "manifest.json"

    if manifest_file.exists():

        if load_json(manifest_file) != manifest:

            raise RuntimeError(
                "Experiment configuration changed. "
                "Archive this experiment directory "
                "before starting a new run."
            )

    else:

        save_json(manifest_file, manifest)

    results = []

    start_time = time.perf_counter()

    for index, question in enumerate(
        questions, start=1
    ):

        question_id = question["question_id"]

        evaluation_file = (
            evaluation_dir
            / f"question_{question_id}.json"
        )

        print(
            f"\nQUESTION {index}/{len(questions)}",
            flush=True
        )

        print("=" * 65)

        print("Question ID:", question_id)

        if evaluation_file.exists():

            print("Loading completed evaluation.")

            result = load_json(evaluation_file)

        else:

            generated = load_or_generate(
                question,
                candidate_dir
            )

            result = evaluate_pilot_question(
                generated
            )

            result = evaluate_conditions(result)

            save_json(
                evaluation_file,
                result
            )

        results.append(result)

        # Save progress after every completed question.

        summary = summarize_results(
            results,
            split
        )

        save_json(
            output_dir / "summary.json",
            summary
        )

        export_csv(
            results,
            output_dir
        )

        print(
            f"\nProgress: "
            f"{index}/{len(questions)}"
        )

        print(
            f"Current run time: "
            f"{(time.perf_counter() - start_time) / 60:.2f} minutes"
        )

    print("\nEXPERIMENT SUMMARY")
    print("=" * 65)

    summary = summarize_results(
        results,
        split
    )

    for method, metrics in (
        summary["conditions"].items()
    ):

        print(f"\nMETHOD: {method}")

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

    print("\nReference failures:", summary[
        "reference_failures"
    ])

    print("\nResults saved to:", output_dir)


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--split",
        choices=[
            "development",
            "evaluation"
        ],
        required=True
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=None
    )

    args = parser.parse_args()

    run_experiment(
        args.split,
        args.limit
    )