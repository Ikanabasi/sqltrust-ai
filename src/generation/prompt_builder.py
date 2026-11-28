from src.database.schema_extractor import (
    get_database_schema
)


def format_schema(schema):

    schema_lines = []

    for table, details in schema.items():

        schema_lines.append(f"TABLE: {table}")

        for column in details["columns"]:

            schema_lines.append(
                f"  {column['name']} "
                f"({column['type']})"
            )

        if details["primary_keys"]:

            keys = ", ".join(
                details["primary_keys"]
            )

            schema_lines.append(
                f"  PRIMARY KEY: {keys}"
            )

        for fk in details["foreign_keys"]:

            schema_lines.append(
                f"  FOREIGN KEY: {fk['column']} "
                f"REFERENCES "
                f"{fk['referenced_table']}"
                f"({fk['referenced_column']})"
            )

        schema_lines.append("")

    return "\n".join(schema_lines)


def build_prompt(db_id, question, evidence=""):

    schema = get_database_schema(db_id)

    formatted_schema = format_schema(schema)

    prompt = f"""
You are an expert PostgreSQL developer.

Generate a SQL query that answers the user's
question using the supplied database schema.

RULES:
1. Generate exactly one PostgreSQL SELECT query.
2. Use only the provided tables and columns.
3. Use appropriate joins and aggregations.
4. Do not modify the database.
5. Do not invent tables or columns.
6. Return a JSON object containing one field named sql.
7. The sql field must contain only the SQL query.
8. Use the evidence when relevant.

DATABASE DOMAIN:
{db_id}

DATABASE SCHEMA:
{formatted_schema}

QUESTION:
{question}

SUPPORTING EVIDENCE:
{evidence}

SQL:
"""

    return prompt.strip()


if __name__ == "__main__":

    prompt = build_prompt(
        db_id="debit_card_specializing",
        question=(
            "What is the ratio of customers who "
            "pay in EUR against customers "
            "who pay in CZK?"
        ),
        evidence=(
            "Count EUR customers divided "
            "by count CZK customers."
        )
    )

    print(prompt)