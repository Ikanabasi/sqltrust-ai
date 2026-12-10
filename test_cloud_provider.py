
from src.generation.llm_client import generate_sql

prompt = """
You have a PostgreSQL table called schools.

Generate SQL to answer:

How many schools are in the database?

Return a JSON object containing one field named sql.
"""

result = generate_sql(prompt, seed=43)

print("\nCLOUD AI TEST")
print("=" * 50)

print("Model:", result["model"])
print("Provider:", result.get("provider", "ollama"))
print("SQL:", result["sql"])
print("Generation time:", result["generation_time_seconds"])
print("Prompt tokens:", result["prompt_tokens"])
print("Completion tokens:", result["completion_tokens"])

assert result["sql"], "No SQL was generated"

print("\nAI generation successful.")
