import time

import psycopg

from src.database.connection import get_connection

from src.validation.validator import validate_sql

from src.validation.syntax_validator import parse_sql

from src.validation.safety_validator import validate_safety

from src.validation.schema_validator import validate_tables


MAX_ROWS = 100000

TIMEOUT_MS = 10000


def execute_query(sql, schema, validation_mode="full"):

    start = time.perf_counter()

    def failure(status, error):

        return {
            "status": status,
            "rows": [],
            "columns": [],
            "row_count": None,
            "error": error,
            "execution_time_seconds": round(
                time.perf_counter() - start,
                6
            )
        }

    if validation_mode not in ("full", "baseline"):

        raise ValueError(
            f"Unknown validation mode: {validation_mode}"
        )


    # Mandatory SQL safety checks

    expression, error = parse_sql(sql)

    if error:

        return failure(
            "PARSE_FAILED",
            error
        )


    safe, error = validate_safety(expression)

    if not safe:

        return failure(
            "POLICY_REJECTED",
            error
        )


    # Mandatory domain isolation

    valid_tables, error = validate_tables(
        expression,
        schema
    )

    if not valid_tables:

        return failure(
            "DOMAIN_REJECTED",
            error
        )


    # Additional structural validation

    if validation_mode == "full":

        validation = validate_sql(sql, schema)

        if not validation["valid"]:

            return failure(
                "VALIDATION_REJECTED",
                validation["rejection_reason"]
            )

    try:

        with get_connection() as conn:

            conn.read_only = True

            with conn.cursor() as cursor:

                cursor.execute(
                    f"SET LOCAL statement_timeout "
                    f"= '{TIMEOUT_MS}ms'"
                )

                cursor.execute(
                    "SET LOCAL lock_timeout = '2s'"
                )

                cursor.execute(
                    "SET LOCAL search_path "
                    "TO pg_catalog, public"
                )

                cursor.execute("""
                    SELECT
                        current_user,
                        current_setting(
                            'transaction_read_only'
                        )
                """)

                user, read_only = cursor.fetchone()

                if (
                    user != "sqltrust_reader"
                    or read_only != "on"
                ):

                    return failure(
                        "SECURITY_REJECTED",
                        "Restricted connection required"
                    )

            with conn.cursor(
                name="sqltrust_result"
            ) as cursor:

                cursor.execute(sql)

                rows = cursor.fetchmany(
                    MAX_ROWS + 1
                )

                columns = [
                    column.name
                    for column in cursor.description
                ]

                if len(rows) > MAX_ROWS:

                    return failure(
                        "RESULT_LIMIT_EXCEEDED",
                        f"Result exceeds {MAX_ROWS} rows"
                    )

            return {
                "status": "SUCCESS",
                "rows": rows,
                "columns": columns,
                "row_count": len(rows),
                "error": None,
                "execution_time_seconds": round(
                    time.perf_counter() - start,
                    6
                )
            }

    except psycopg.errors.QueryCanceled as error:

        return failure(
            "QUERY_TIMEOUT",
            str(error)
        )

    except psycopg.Error as error:

        return failure(
            "EXECUTION_FAILED",
            str(error)
        )