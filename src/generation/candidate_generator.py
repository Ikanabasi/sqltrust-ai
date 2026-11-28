import json
from pathlib import Path

from src.database.benchmark_loader import (
    load_questions
)

from src.generation.prompt_builder import (
    build_prompt
)

from src.generation.ollama_client import (
    generate_sql
)

from src.generation.sql_cleaner import (
    clean_sql
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

CACHE_DIR = PROJECT_ROOT / "results" / "candidates"

CACHE_DIR.mkdir(
    parents=True,
    exist_ok=True
)

NUM_CANDIDATES = 5


def generate_candidates(question_record):

    question_id = question_record["question_id"]

    db_id = question_record["db_id"]

    question = question_record["question"]

    evidence = question_record.get("evidence") or ""

    prompt = build_prompt(
        db_id=db_id,
        question=question,
        evidence=evidence
    )

    candidates = []

    print(f"\nQuestion ID: {question_id}")
    print(f"Database: {db_id}")
    print(f"Question: {question}")

    for candidate_id in range(
        1, NUM_CANDIDATES + 1
    ):

        print(
            f"\nGenerating candidate "
            f"{candidate_id}/{NUM_CANDIDATES}...",
            flush=True
        )

        seed = 42 + candidate_id

        try:

            result = generate_sql(
                prompt,
                seed=seed
            )

            sql = result["sql"]

            candidate = {
                "candidate_id": candidate_id,
                "sql": sql,
                "status": (
                    "GENERATED"
                    if sql
                    else "GENERATION_FAILED"
                ),
                **result
            }

            print(sql)

            print(
                "Generation time:",
                result["generation_time_seconds"],
                "seconds"
            )

        except Exception as error:

            candidate = {
                "candidate_id": candidate_id,
                "seed": seed,
                "sql": None,
                "status": "GENERATION_FAILED",
                "error": str(error)
            }

            print(f"Generation failed: {error}")

        candidates.append(candidate)

    return {
        "question_id": question_id,
        "db_id": db_id,
        "question": question,
        "evidence": evidence,
        "difficulty": question_record.get(
            "difficulty"
        ),
        "prompt": prompt,
        "candidates": candidates
    }


def save_candidates(result):

    question_id = result["question_id"]

    output_file = (
        CACHE_DIR / f"question_{question_id}.json"
    )

    if output_file.exists():

        raise FileExistsError(
            f"Candidate cache already exists: "
            f"{output_file}"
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

    print(f"\nSaved candidates to: {output_file}")


if __name__ == "__main__":

    questions = load_questions()

    sample_question = questions[0]

    result = generate_candidates(
        sample_question
    )

    save_candidates(result)

    print("\nGENERATION SUMMARY")
    print("=" * 50)

    successful = sum(
        candidate["status"] == "GENERATED"
        for candidate in result["candidates"]
    )

    print(f"Total candidates: {NUM_CANDIDATES}")
    print(f"Generated: {successful}")
    print(f"Failed: {NUM_CANDIDATES - successful}")