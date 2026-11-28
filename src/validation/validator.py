import time

from src.validation.syntax_validator import (
    parse_sql
)

from src.validation.safety_validator import (
    validate_safety
)

from src.validation.schema_validator import (
    validate_tables,
    validate_columns
)


def validate_sql(sql, schema):

    start = time.perf_counter()

    checks = {
        "syntax": "NOT_RUN",
        "safety": "NOT_RUN",
        "tables": "NOT_RUN",
        "columns": "NOT_RUN"
    }

    def result(valid, reason=None):

        return {
            "valid": valid,
            "checks": checks,
            "rejection_reason": reason,
            "validation_time_seconds": round(
                time.perf_counter() - start,
                6
            )
        }

    # STEP 1: Syntax validation

    expression, error = parse_sql(sql)

    if error:

        checks["syntax"] = "FAILED"

        return result(False, error)

    checks["syntax"] = "PASSED"

    # STEP 2: Safety validation

    safe, error = validate_safety(expression)

    if not safe:

        checks["safety"] = "FAILED"

        return result(False, error)

    checks["safety"] = "PASSED"

    # STEP 3: Table validation

    valid_tables, error = validate_tables(
        expression,
        schema
    )

    if not valid_tables:

        checks["tables"] = "FAILED"

        return result(False, error)

    checks["tables"] = "PASSED"

    # STEP 4: Column validation

    valid_columns, error = validate_columns(
        expression,
        schema
    )

    if not valid_columns:

        checks["columns"] = "FAILED"

        return result(False, error)

    checks["columns"] = "PASSED"

    return result(True)