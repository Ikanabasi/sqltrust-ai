
from src.generation.candidate_generator import (
    generate_candidates
)

question = {
    "question_id": "cloud_test_001",
    "db_id": "california_schools",
    "question": "How many schools are in the database?",
    "evidence": "",
    "difficulty": "simple"
}

result = generate_candidates(question)

print("\nCLOUD GENERATION SUMMARY")
print("=" * 50)

for candidate in result["candidates"]:

    print(
        "Candidate:",
        candidate["candidate_id"]
    )

    print("Status:", candidate["status"])
    print("SQL:", candidate["sql"])
    print("Model:", candidate.get("model"))
    if candidate["status"] == "GENERATION_FAILED":
        print("Error:", candidate.get("error"))
        print("Raw output:", candidate.get("raw_output"))
        print("Finish reason:", candidate.get("done_reason"))
    print()

successful = sum(
    candidate["status"] == "GENERATED"
    for candidate in result["candidates"]
)

print("Successful candidates:", successful)
print("Total candidates:", len(result["candidates"]))
