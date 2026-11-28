import sqlglot

from sqlglot.errors import (
    ParseError,
    TokenError,
    SqlglotError
)


def parse_sql(sql):

    if not isinstance(sql, str) or not sql.strip():

        return None, "EMPTY_SQL"

    try:

        statements = sqlglot.parse(
            sql,
            read="postgres"
        )

        if len(statements) != 1:

            return None, "MULTIPLE_STATEMENTS"

        if statements[0] is None:

            return None, "EMPTY_SQL"

        return statements[0], None

    except TokenError as error:

        return None, f"TOKEN_ERROR: {error}"

    except ParseError as error:

        return None, f"SYNTAX_ERROR: {error}"

    except SqlglotError as error:

        return None, f"SQLGLOT_ERROR: {error}"