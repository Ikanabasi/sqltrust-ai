import json
import random
import hashlib

from collections import defaultdict, Counter
from pathlib import Path

from sqlglot import exp

from src.database.benchmark_loader import (
    load_questions,
    QUESTIONS_FILE
)

from src.validation.syntax_validator import (
    parse_sql
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

OUTPUT_DIR = PROJECT_ROOT / "data" / "splits"

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)

RANDOM_SEED = 42

DEV_SIZE = 100

TEST_SIZE = 200

EXCLUDED_IDS = {1471}


def prepare_questions(questions):

    seen = set()

    prepared = []

    excluded = Counter()

    for question in questions:

        if question["question_id"] in EXCLUDED_IDS:

            excluded["pilot_question"] += 1

            continue

        # Keep only SELECT-based reference queries

        expression, error = parse_sql(
            question["SQL"]
        )

        if error or not isinstance(
            expression,
            (
                exp.Select,
                exp.Union,
                exp.Intersect,
                exp.Except
            )
        ):

            excluded["non_select_or_unparseable"] += 1

            continue

        blocked = {
            "insert", "update", "delete",
            "create", "drop", "alter",
            "into", "merge", "lock"
        }

        if any(
            node.key.lower() in blocked
            for node in expression.walk()
        ):

            excluded["prohibited_reference"] += 1

            continue

        # Detect duplicate questions

        normalized_question = " ".join(
            question["question"].lower().split()
        )

        key = (
            question["db_id"],
            normalized_question
        )

        if key in seen:

            excluded["duplicate"] += 1

            continue

        seen.add(key)

        # Do not include reference SQL in
        # generation-facing dataset files

        prepared.append({
            "question_id": question["question_id"],
            "db_id": question["db_id"],
            "question": question["question"],
            "evidence": question.get("evidence") or "",
            "difficulty": question.get(
                "difficulty", "unknown"
            )
        })

    return prepared, dict(excluded)


def stratified_sample(questions, sample_size, rng):

    if sample_size > len(questions):

        raise ValueError(
            "Not enough eligible questions."
        )

    groups = defaultdict(list)

    # Group by database and difficulty

    for question in questions:

        key = (
            question["db_id"],
            question["difficulty"]
        )

        groups[key].append(question)

    allocations = {}

    fractions = []

    for key in sorted(groups):

        group = groups[key]

        exact = (
            len(group)
            / len(questions)
            * sample_size
        )

        allocations[key] = int(exact)

        fractions.append((
            exact - int(exact),
            key
        ))

    remaining = (
        sample_size - sum(allocations.values())
    )

    # Allocate remaining slots proportionally

    fractions.sort(
        key=lambda item: (-item[0], item[1])
    )

    for _, key in fractions[:remaining]:

        allocations[key] += 1

    selected = []

    unselected = []

    for key in sorted(groups):

        group = sorted(
            groups[key],
            key=lambda q: q["question_id"]
        )

        rng.shuffle(group)

        count = allocations[key]

        selected.extend(group[:count])

        unselected.extend(group[count:])

    rng.shuffle(selected)

    return selected, unselected


def create_splits():

    questions = load_questions()

    prepared, excluded = prepare_questions(
        questions
    )

    rng = random.Random(RANDOM_SEED)

    development, remaining = stratified_sample(
        prepared,
        DEV_SIZE,
        rng
    )

    evaluation, unused = stratified_sample(
        remaining,
        TEST_SIZE,
        rng
    )

    dev_ids = {
        q["question_id"]
        for q in development
    }

    test_ids = {
        q["question_id"]
        for q in evaluation
    }

    assert len(dev_ids) == DEV_SIZE

    assert len(test_ids) == TEST_SIZE

    assert not dev_ids.intersection(test_ids)

    return development, evaluation, {
        "original_questions": len(questions),
        "eligible_questions": len(prepared),
        "development_questions": len(development),
        "evaluation_questions": len(evaluation),
        "unused_questions": len(unused),
        "excluded": excluded,
        "random_seed": RANDOM_SEED,
        "overlap": 0,
        "source_file": QUESTIONS_FILE.name,
        "source_sha256": hashlib.sha256(
            QUESTIONS_FILE.read_bytes()
        ).hexdigest()
    }


def save_json(filename, data):

    path = OUTPUT_DIR / filename

    with path.open("x", encoding="utf-8") as file:

        json.dump(
            data,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("Saved:", path)


def print_distribution(name, questions):

    print(f"\n{name}")
    print("-" * 60)

    databases = Counter(
        q["db_id"] for q in questions
    )

    difficulties = Counter(
        q["difficulty"] for q in questions
    )

    print("\nDATABASE DISTRIBUTION")

    for db_id, count in sorted(databases.items()):

        print(f"{db_id:30} {count:>5}")

    print("\nDIFFICULTY DISTRIBUTION")

    for difficulty, count in sorted(
        difficulties.items()
    ):

        print(f"{difficulty:20} {count:>5}")


if __name__ == "__main__":

    filenames = [
        "development.json",
        "evaluation.json",
        "split_manifest.json"
    ]

    if any(
        (OUTPUT_DIR / name).exists()
        for name in filenames
    ):

        raise FileExistsError(
            "Dataset split already exists. "
            "Do not overwrite a frozen split."
        )

    development, evaluation, manifest = (
        create_splits()
    )

    print("SQLTRUST AI - DATASET PREPARATION")
    print("=" * 60)

    for key, value in manifest.items():

        print(f"{key}: {value}")

    print_distribution(
        "DEVELOPMENT DATASET",
        development
    )

    print_distribution(
        "HELD-OUT EVALUATION DATASET",
        evaluation
    )

    save_json(
        "development.json",
        development
    )

    save_json(
        "evaluation.json",
        evaluation
    )

    save_json(
        "split_manifest.json",
        manifest
    )

    print("\nDataset preparation completed.")