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

from src.database.schema_extractor import (
    get_database_schema
)

from src.validation.validator import (
    validate_sql
)


question = load_questions()[0]

prompt = build_prompt(
    db_id=question["db_id"],
    question=question["question"],
    evidence=question.get("evidence") or ""
)

print("TESTING LOCAL SQL GENERATION")
print("=" * 50)

print("Question:", question["question"])

result = generate_sql(prompt)

sql = result["sql"]

print("\nGENERATED SQL:")
print(sql)

print("\nGENERATION METADATA:")

print("Model:", result["model"])

print(
    "Generation time:",
    result["generation_time_seconds"],
    "seconds"
)

print(
    "Completion tokens:",
    result["completion_tokens"]
)

print(
    "Done reason:",
    result["done_reason"]
)

schema = get_database_schema(
    question["db_id"]
)

validation = validate_sql(
    sql,
    schema
)

print("\nVALIDATION RESULT:")

for check, status in validation["checks"].items():

    print(f"{check}: {status}")

print("Valid:", validation["valid"])

print(
    "Rejection reason:",
    validation["rejection_reason"]
)