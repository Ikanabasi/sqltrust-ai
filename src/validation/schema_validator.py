from sqlglot import exp

from sqlglot.optimizer.qualify import qualify
from sqlglot.optimizer.scope import traverse_scope
from sqlglot.optimizer.normalize_identifiers import (
    normalize_identifiers
)


def validate_tables(expression, schema):

    allowed_tables = set(schema)

    normalized = normalize_identifiers(
        expression.copy(),
        dialect="postgres"
    )

    invalid_tables = []

    for scope in traverse_scope(normalized):

        for source in scope.sources.values():

            if not isinstance(
                source,
                exp.Table
            ):
                continue

            table_name = source.name

            if (
                source.catalog
                or source.db not in ("", "public")
                or table_name not in allowed_tables
            ):

                invalid_tables.append(
                    source.sql(dialect="postgres")
                )

    if invalid_tables:

        return (
            False,
            "INVALID_TABLE: "
            + ", ".join(sorted(set(invalid_tables)))
        )

    return True, None


def build_sqlglot_schema(schema):

    return {
        table_name: {
            column["name"]: "UNKNOWN"
            for column in details["columns"]
        }
        for table_name, details in schema.items()
    }


def validate_columns(expression, schema):

    sqlglot_schema = build_sqlglot_schema(
        schema
    )

    try:

        qualify(
            expression.copy(),
            dialect="postgres",
            schema=sqlglot_schema,
            validate_qualify_columns=True,
            allow_partial_qualification=False,
            identify=False
        )

        return True, None

    except Exception as error:

        return (
            False,
            f"COLUMN_RESOLUTION_ERROR: {error}"
        )