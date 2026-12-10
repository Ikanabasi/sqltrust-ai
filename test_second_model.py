
import os

os.environ["DB_MODE"] = "local"
os.environ["LLM_PROVIDER"] = "ollama"
os.environ["MODEL_NAME"] = "qwen3:4b"

from src.generation.candidate_generator import (
    generate_candidates
)

question = {
    "question_id": "second_model_test",
    "db_id": "california_schools",
    "question": "How many schools are in the database?",
    "evidence": "",
    "difficulty": "simple"
}

result = generate_candidates(question)

print("\nSECOND MODEL TEST")
print("=" * 60)

for candidate in result["candidates"]:

    print("\nCandidate:", candidate["candidate_id"])
    print("Model:", candidate.get("model"))
    print("Temperature:", candidate.get("temperature"))
    print("Status:", candidate.get("status"))
    print("SQL:", candidate.get("sql"))
    print("Time:", candidate.get("generation_time_seconds"))
    print("Error:", candidate.get("error"))
    print("Finish reason:", candidate.get("done_reason"))

successful = sum(
    c["status"] == "GENERATED"
    for c in result["candidates"]
)

print("\nSuccessful candidates:", successful)
print("Total candidates:", len(result["candidates"]))
