from src.database.schema_extractor import (
    get_database_schema
)

from src.execution.query_executor import (
    execute_query
)


if __name__ == "__main__":

    schema = get_database_schema(
        "financial"
    )

    queries = {
        "Valid query": """
            SELECT COUNT(*)
            FROM account;
        """,

        "Invalid column": """
            SELECT nonexistent_column
            FROM account;
        """,

        "Unsafe query": """
            DELETE FROM account;
        """,

        "Empty result": """
            SELECT account_id
            FROM account
            WHERE 1 = 0;
        """,

        "Execution error": """
            SELECT 1 / 0;
        """,

        "Prohibited function": """
            SELECT pg_sleep(20);
        """
    }

    print("SQLTRUST AI - EXECUTION TEST")
    print("=" * 50)

    for name, sql in queries.items():

        result = execute_query(sql, schema)

        print(f"\nTEST: {name}")
        print("Status:", result["status"])
        print("Rows:", result["rows"])
        print("Error:", result["error"])

        print(
            "Execution time:",
            result["execution_time_seconds"],
            "seconds"
        )