import json
import time
import statistics

from pathlib import Path

from src.generation.candidate_generator import (
    generate_candidates
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DEV_FILE = (
    PROJECT_ROOT
    / "data"
    / "splits"
    / "development.json"
)

PILOT_DIR = (
    PROJECT_ROOT
    / "results"
    / "pilot"
)

PILOT_DIR.mkdir(
    parents=True,
    exist_ok=True
)

PILOT_SIZE = 10


def run_pilot():

    with DEV_FILE.open(
        encoding="utf-8"
    ) as file:

        questions = json.load(file)

    selected = questions[:PILOT_SIZE]

    all_results = []

    start = time.perf_counter()

    for index, question in enumerate(
        selected, start=1
    ):

        question_id = question["question_id"]

        output_file = (
            PILOT_DIR
            / f"question_{question_id}.json"
        )

        print(
            f"\nQUESTION {index}/{PILOT_SIZE}",
            flush=True
        )

        print("=" * 60)

        # Resume from existing cached results

        if output_file.exists():

            print("Using cached pilot results.")

            with output_file.open(
                encoding="utf-8"
            ) as file:

                result = json.load(file)

        else:

            result = generate_candidates(
                question
            )

            temp_file = output_file.with_suffix(
                ".tmp"
            )

            with temp_file.open(
                "w",
                encoding="utf-8"
            ) as file:

                json.dump(
                    result,
                    file,
                    indent=4,
                    ensure_ascii=False
                )

            temp_file.replace(output_file)

        all_results.append(result)

    candidates = [
        candidate
        for result in all_results
        for candidate in result["candidates"]
    ]

    successful = [
        candidate
        for candidate in candidates
        if candidate.get("status") == "GENERATED"
        and candidate.get("sql")
    ]

    times = [
        candidate["generation_time_seconds"]
        for candidate in candidates
        if candidate.get(
            "generation_time_seconds"
        ) is not None
    ]

    average = (
        statistics.mean(times)
        if times
        else None
    )

    summary = {
        "questions": len(all_results),
        "total_candidates": len(candidates),
        "successful_generation": len(successful),
        "failed_generation": (
            len(candidates) - len(successful)
        ),
        "average_generation_seconds": (
            round(average, 3)
            if average is not None
            else None
        ),
        "estimated_generation_hours": (
            round(average * 1500 / 3600, 2)
            if average is not None
            else None
        ),
        "current_run_seconds": round(
            time.perf_counter() - start, 3
        )
    }

    print("\nPILOT EXPERIMENT SUMMARY")
    print("=" * 60)

    for key, value in summary.items():

        print(f"{key}: {value}")

    with (PILOT_DIR / "summary.json").open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(summary, file, indent=4)


if __name__ == "__main__":

    run_pilot()