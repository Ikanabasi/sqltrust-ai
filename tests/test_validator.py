import pytest

from src.validation.validator import validate_sql


SCHEMA = {
    "account": {
        "columns": [
            {"name": "account_id", "type": "bigint"},
            {"name": "district_id", "type": "bigint"},
            {"name": "frequency", "type": "text"}
        ]
    },

    "loan": {
        "columns": [
            {"name": "loan_id", "type": "bigint"},
            {"name": "account_id", "type": "bigint"},
            {"name": "amount", "type": "bigint"}
        ]
    }
}


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT account_id FROM account",

        "SELECT COUNT(*) FROM account",

        "SELECT SUM(amount) FROM loan",

        """
        SELECT a.account_id, l.amount
        FROM account a
        JOIN loan l
            ON a.account_id = l.account_id
        """,

        """
        SELECT account_id
        FROM loan
        WHERE amount > 1000
        """,

        """
        WITH loan_totals AS (
            SELECT account_id, SUM(amount) AS total
            FROM loan
            GROUP BY account_id
        )
        SELECT account_id, total
        FROM loan_totals
        """
    ]
)
def test_valid_queries(sql):

    result = validate_sql(sql, SCHEMA)

    assert result["valid"] is True, result


@pytest.mark.parametrize(
    "sql, expected_check",
    [
        ("", "syntax"),

        ("SELECT (", "syntax"),

        (
            "SELECT * FROM nonexistent_table",
            "tables"
        ),

        (
            "SELECT fake_column FROM account",
            "columns"
        ),

        (
            "DELETE FROM account",
            "safety"
        ),

        (
            "DROP TABLE account",
            "safety"
        ),

        (
            "UPDATE loan SET amount = 0",
            "safety"
        ),

        (
            "SELECT * FROM account; DROP TABLE loan;",
            "syntax"
        ),

        (
            "SELECT account_id FROM loan l "
            "JOIN account a "
            "ON l.account_id = a.account_id",
            "columns"
        ),

        (
            "SELECT * FROM pg_catalog.pg_class",
            "tables"
        ),

        (
            "SELECT * FROM public.customers",
            "tables"
        ),

        (
            "SELECT * INTO copied_account FROM account",
            "safety"
        )
    ]
)
def test_invalid_queries(sql, expected_check):

    result = validate_sql(sql, SCHEMA)

    assert result["valid"] is False, result

    assert (
        result["checks"][expected_check]
        == "FAILED"
    ), result

@pytest.mark.parametrize(
    "sql",
    [
        """
        SELECT account_id
        FROM account
        WHERE account_id > 100
        AND district_id = 1
        """,

        """
        SELECT account_id
        FROM account
        WHERE district_id = 1
        OR district_id = 2
        """,

        """
        SELECT account_id
        FROM account
        WHERE NOT district_id IS NULL
        """,

        """
        SELECT account_id
        FROM account
        WHERE account_id > 100
        AND (
            district_id = 1
            OR district_id = 2
        )
        """,

        """
        SELECT SUBSTRING(frequency, 1, 3)
        FROM account
        """
    ]
)
def test_valid_logical_and_string_expressions(sql):

    result = validate_sql(sql, SCHEMA)

    assert result["valid"] is True, result


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT pg_sleep(20)",

        "SELECT pg_read_file('test.txt')",

        "SELECT set_config('search_path', 'public', false)"
    ]
)
def test_prohibited_functions(sql):

    result = validate_sql(sql, SCHEMA)

    assert result["valid"] is False, result

    assert result["checks"]["safety"] == "FAILED"

@pytest.mark.parametrize(
    "sql",
    [
        """
        SELECT DATE('2014-09-01')
        FROM account
        """,

        """
        SELECT SPLIT_PART('12:30:45', ':', 1)
        FROM account
        """,

        """
        SELECT account_id
        FROM account
        WHERE EXISTS (
            SELECT 1
            FROM loan
        )
        """
    ]
)
def test_additional_benchmark_expressions(sql):

    result = validate_sql(sql, SCHEMA)

    assert result["valid"] is True, result