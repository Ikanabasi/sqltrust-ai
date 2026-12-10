import json
import hashlib

from datetime import datetime, timezone
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent

EXPERIMENT_DIR = (
    PROJECT_ROOT
    / "results"
    / "official_experiment"
)

DEVELOPMENT_DIR = EXPERIMENT_DIR / "development"

SUMMARY_FILE = DEVELOPMENT_DIR / "summary.json"

MANIFEST_FILE = DEVELOPMENT_DIR / "manifest.json"

OUTPUT_FILE = EXPERIMENT_DIR / "selected_threshold.json"

TARGET_ACCURACY = 0.90

FALLBACK_THRESHOLD = 1.0

THRESHOLDS = [0.4, 0.6, 0.8, 1.0]


def load_json(path):

    with path.open(encoding="utf-8") as file:

        return json.load(file)


def select_threshold():

    summary = load_json(SUMMARY_FILE)

    manifest = load_json(MANIFEST_FILE)

    if summary["processed_questions"] != 100:

        raise ValueError(
            "Development experiment is incomplete."
        )

    if summary["reference_failures"] != 0:

        raise ValueError(
            "Unresolved development reference failures."
        )

    if summary["evaluable_questions"] != 100:

        raise ValueError(
            "Expected 100 evaluable questions."
        )

    results = []

    for threshold in THRESHOLDS:

        method = f"D_{int(threshold * 100)}"

        metrics = summary["conditions"][method]

        if metrics["total_questions"] != 100:

            raise ValueError(
                f"Incomplete results for {method}"
            )

        results.append({
            "threshold": threshold,

            "accuracy": metrics["accuracy"],

            "coverage": metrics["coverage"],

            "correct_answer_yield":
                metrics["correct_answer_yield"],

            "accepted_answers":
                metrics["accepted_answers"],

            "correct_answers":
                metrics["correct_answers"]
        })

    eligible = [

        result

        for result in results

        if result["accuracy"] is not None

        and result["accuracy"] >= TARGET_ACCURACY
    ]

    if eligible:

        selected = max(
            eligible,
            key=lambda result: (
                result["coverage"],
                result["accuracy"],
                result["threshold"]
            )
        )

        reason = "TARGET_ACCURACY_SATISFIED"

        target_met = True

    else:

        selected = next(
            result
            for result in results
            if result["threshold"]
            == FALLBACK_THRESHOLD
        )

        reason = "PREDETERMINED_FALLBACK"

        target_met = False

    decision = {
        "experiment": "sqltrust_bird_v1",

        "selected_at_utc": datetime.now(
            timezone.utc
        ).isoformat(),

        "development_questions": 100,

        "target_accuracy": TARGET_ACCURACY,

        "target_met": target_met,

        "selection_reason": reason,

        "selected_threshold": selected["threshold"],

        "development_metrics": selected,

        "all_threshold_results": results,

        "development_manifest": manifest,

        "development_summary_sha256":
            hashlib.sha256(
                SUMMARY_FILE.read_bytes()
            ).hexdigest()
    }

    with OUTPUT_FILE.open(
        "x",
        encoding="utf-8"
    ) as file:

        json.dump(
            decision,
            file,
            indent=4
        )

    print("SQLTRUST AI - THRESHOLD SELECTION")

    print("=" * 60)

    for result in results:

        accuracy = result["accuracy"]

        display = (
            f"{accuracy:.2%}"
            if accuracy is not None
            else "N/A"
        )

        print(
            f"Threshold: {result['threshold']:.0%}"
            f" | Accuracy: {display}"
            f" | Coverage: {result['coverage']:.2%}"
        )

    print("\nFINAL THRESHOLD DECISION")

    print("-" * 60)

    print(
        "Selected threshold:",
        f"{selected['threshold']:.0%}"
    )

    print(
        "Target accuracy:",
        f"{TARGET_ACCURACY:.0%}"
    )

    print("Target achieved:", target_met)

    print("Selection reason:", reason)

    print("\nSaved to:", OUTPUT_FILE)


if __name__ == "__main__":

    select_threshold()