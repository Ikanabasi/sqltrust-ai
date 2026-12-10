import json

from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parent

EXPERIMENT_DIR = (
    ROOT / "results" / "official_experiment"
)

OUTPUT_DIR = ROOT / "results" / "statistical_analysis"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

BOOTSTRAP_ITERATIONS = 2000
RANDOM_ITERATIONS = 10000
SEED = 42

METHODS = [
    "A", "B", "C",
    "D_40", "D_60", "D_80", "D_100"
]


def load_results(split):

    path = (
        EXPERIMENT_DIR
        / split
        / "question_results.csv"
    )

    df = pd.read_csv(path)

    df["configuration"] = df.apply(
        lambda row: (
            f"D_{round(float(row['threshold']) * 100)}"
            if row["method"] == "D"
            else row["method"]
        ),
        axis=1
    )

    df["accepted"] = (
        df["decision"] == "ACCEPTED"
    ).astype(int)

    df["is_correct"] = (
        df["correct"]
        .astype(str)
        .str.strip()
        .str.lower()
        .eq("true")
        & df["accepted"].eq(1)
    ).astype(int)

    if df.duplicated(
        ["question_id", "configuration"]
    ).any():

        raise ValueError(
            "Duplicate question-method records."
        )

    expected = 100 if split == "development" else 200

    if df["question_id"].nunique() != expected:

        raise ValueError(
            f"Expected {expected} questions."
        )

    if set(df["configuration"]) != set(METHODS):

        raise ValueError(
            "Missing experimental configurations."
        )

    counts = df.groupby("question_id").size()

    if not counts.eq(len(METHODS)).all():

        raise ValueError(
            "Incomplete paired experiment records."
        )

    return df


def calculate_metrics(accepted, correct):

    total = len(accepted)

    accepted_count = accepted.sum()

    correct_count = correct.sum()

    return {

        "accuracy": (
            float(correct_count / accepted_count)
            if accepted_count > 0
            else np.nan
        ),

        "coverage": float(
            accepted_count / total
        ),

        "yield": float(
            correct_count / total
        )
    }


def confidence_interval(values):

    values = np.asarray(
        values,
        dtype=float
    )

    values = values[np.isfinite(values)]

    if len(values) == 0:

        return None, None

    lower, upper = np.percentile(
        values,
        [2.5, 97.5]
    )

    return float(lower), float(upper)


def bootstrap_analysis(df, split):

    rng = np.random.default_rng(SEED)

    accepted = df.pivot(
        index="question_id",
        columns="configuration",
        values="accepted"
    )[METHODS].to_numpy()

    correct = df.pivot(
        index="question_id",
        columns="configuration",
        values="is_correct"
    )[METHODS].to_numpy()

    total = len(accepted)

    # Use identical resampled question indices
    # across all experimental conditions.

    indices = rng.integers(
        0,
        total,
        size=(BOOTSTRAP_ITERATIONS, total)
    )

    bootstrap = {}

    output = []

    for column, method in enumerate(METHODS):

        observed = calculate_metrics(
            accepted[:, column],
            correct[:, column]
        )

        samples = {

            "accuracy": [],
            "coverage": [],
            "yield": []
        }

        for sample in indices:

            metrics = calculate_metrics(
                accepted[sample, column],
                correct[sample, column]
            )

            for metric, value in metrics.items():

                samples[metric].append(value)

        bootstrap[method] = samples

        for metric in observed:

            lower, upper = confidence_interval(
                samples[metric]
            )

            output.append({

                "split": split,

                "method": method,

                "metric": metric,

                "observed": observed[metric],

                "ci_lower": lower,

                "ci_upper": upper,

                "valid_iterations": int(
                    np.isfinite(
                        samples[metric]
                    ).sum()
                )
            })

    return pd.DataFrame(output), bootstrap


def paired_comparison(bootstrap, selected_method):

    output = []

    comparisons = [

        ("B", "A"),

        ("C", "B"),

        (selected_method, "B"),

        (selected_method, "C")
    ]

    for first, second in comparisons:

        for metric in (
            "accuracy", "coverage", "yield"
        ):

            differences = (

                np.asarray(
                    bootstrap[first][metric]
                )

                - np.asarray(
                    bootstrap[second][metric]
                )
            )

            valid = differences[
                np.isfinite(differences)
            ]

            lower, upper = confidence_interval(
                valid
            )

            output.append({

                "comparison": f"{first} - {second}",

                "metric": metric,

                "mean_difference": (
                    float(valid.mean())
                    if len(valid)
                    else None
                ),

                "ci_lower": lower,

                "ci_upper": upper,

                "valid_iterations": len(valid)
            })

    return pd.DataFrame(output)


def matched_coverage_baseline(df):

    rng = np.random.default_rng(SEED)

    baseline = df[
        (df["configuration"] == "B")
        & (df["accepted"] == 1)
    ]

    baseline_correct = (
        baseline["is_correct"].to_numpy()
    )

    output = []

    for method in METHODS[3:]:

        selected = df[
            (df["configuration"] == method)
            & (df["accepted"] == 1)
        ]

        sample_size = len(selected)

        if (
            sample_size == 0
            or sample_size > len(baseline)
        ):

            continue

        observed = selected[
            "is_correct"
        ].mean()

        random_scores = []

        for _ in range(RANDOM_ITERATIONS):

            sample = rng.choice(
                baseline_correct,
                size=sample_size,
                replace=False
            )

            random_scores.append(
                sample.mean()
            )

        random_scores = np.asarray(
            random_scores
        )

        lower, upper = confidence_interval(
            random_scores
        )

        tail_probability = (

            1 + np.sum(
                random_scores >= observed
            )

        ) / (RANDOM_ITERATIONS + 1)

        output.append({

            "method": method,

            "matched_answers": sample_size,

            "observed_accuracy": float(
                observed
            ),

            "expected_random_accuracy": float(
                baseline_correct.mean()
            ),

            "simulated_random_accuracy": float(
                random_scores.mean()
            ),

            "random_lower_95": lower,

            "random_upper_95": upper,

            "accuracy_advantage": float(
                observed
                - baseline_correct.mean()
            ),

            "random_tail_probability": float(
                tail_probability
            ),

            "iterations": RANDOM_ITERATIONS
        })

    return pd.DataFrame(output)


def subgroup_analysis(df, column):

    output = []

    for (group, method), rows in df.groupby(
        [column, "configuration"]
    ):

        metrics = calculate_metrics(
            rows["accepted"].to_numpy(),
            rows["is_correct"].to_numpy()
        )

        output.append({

            column: group,

            "method": method,

            "questions": len(rows),

            "accepted": int(
                rows["accepted"].sum()
            ),

            "correct": int(
                rows["is_correct"].sum()
            ),

            **metrics
        })

    return pd.DataFrame(output)


def main():

    print("SQLTRUST AI - STATISTICAL ANALYSIS")

    print("=" * 65)

    threshold_path = (
        EXPERIMENT_DIR
        / "selected_threshold.json"
    )

    with threshold_path.open(
        encoding="utf-8"
    ) as file:

        threshold_record = json.load(file)

    selected_threshold = threshold_record[
        "selected_threshold"
    ]

    selected_method = (
        f"D_{round(selected_threshold * 100)}"
    )

    print("Frozen method:", selected_method)

    development = load_results("development")

    heldout = load_results("evaluation")

    overlap = set(
        development["question_id"]
    ) & set(
        heldout["question_id"]
    )

    if overlap:

        raise ValueError(
            "Development and held-out overlap."
        )

    dev_ci, _ = bootstrap_analysis(
        development,
        "development"
    )

    test_ci, bootstrap = bootstrap_analysis(
        heldout,
        "heldout"
    )

    intervals = pd.concat(
        [dev_ci, test_ci],
        ignore_index=True
    )

    intervals.to_csv(
        OUTPUT_DIR / "confidence_intervals.csv",
        index=False
    )

    paired = paired_comparison(
        bootstrap,
        selected_method
    )

    paired.to_csv(
        OUTPUT_DIR / "paired_comparisons.csv",
        index=False
    )

    random_baseline = matched_coverage_baseline(
        heldout
    )

    random_baseline.to_csv(
        OUTPUT_DIR / "matched_coverage.csv",
        index=False
    )

    difficulty = subgroup_analysis(
        heldout,
        "difficulty"
    )

    difficulty.to_csv(
        OUTPUT_DIR / "difficulty_analysis.csv",
        index=False
    )

    domains = subgroup_analysis(
        heldout,
        "db_id"
    )

    domains.to_csv(
        OUTPUT_DIR / "domain_analysis.csv",
        index=False
    )

    print("\nHELD-OUT ACCURACY CONFIDENCE INTERVALS")

    print("-" * 65)

    for _, row in test_ci[
        test_ci["metric"] == "accuracy"
    ].iterrows():

        print(

            f"{row['method']:8}"

            f" Accuracy: {row['observed']:.2%}"

            f" | 95% CI: "

            f"[{row['ci_lower']:.2%}, "

            f"{row['ci_upper']:.2%}]"
        )

    print("\nMATCHED-COVERAGE RANDOM BASELINE")

    print("-" * 65)

    for _, row in random_baseline.iterrows():

        print(f"\nMethod: {row['method']}")

        print(
            "Matched answers:",
            row["matched_answers"]
        )

        print(
            "Agreement accuracy:",
            f"{row['observed_accuracy']:.2%}"
        )

        print(
            "Random accuracy:",
            f"{row['simulated_random_accuracy']:.2%}"
        )

        print(
            "Random 95% interval:",
            f"[{row['random_lower_95']:.2%}, "
            f"{row['random_upper_95']:.2%}]"
        )

        print(
            "Accuracy advantage:",
            f"{row['accuracy_advantage'] * 100:.2f} pp"
        )

        print(
            "Random tail probability:",
            f"{row['random_tail_probability']:.5f}"
        )

    print("\nPAIRED COMPARISONS")

    print("-" * 65)

    print(
        paired.to_string(index=False)
    )

    print("\nAnalysis completed.")

    print("Results saved to:", OUTPUT_DIR)


if __name__ == "__main__":

    main()