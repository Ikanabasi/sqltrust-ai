from src.database.connection import get_connection

from src.database.benchmark_loader import (
    get_domain_tables,
    get_database_ids
)


def get_tables():

    query = """
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'public'
          AND table_type = 'BASE TABLE'
        ORDER BY table_name;
    """

    with get_connection() as conn:
        with conn.cursor() as cursor:

            cursor.execute(query)

            return [
                row[0]
                for row in cursor.fetchall()
            ]


def get_columns(table_name):

    query = """
        SELECT
            column_name,
            data_type,
            is_nullable
        FROM information_schema.columns
        WHERE table_schema = 'public'
          AND table_name = %s
        ORDER BY ordinal_position;
    """

    with get_connection() as conn:
        with conn.cursor() as cursor:

            cursor.execute(query, (table_name,))

            return [
                {
                    "name": row[0],
                    "type": row[1],
                    "nullable": row[2] == "YES"
                }
                for row in cursor.fetchall()
            ]


def get_primary_keys(table_name):

    query = """
        SELECT a.attname
        FROM pg_catalog.pg_constraint c
        JOIN pg_catalog.pg_class t
            ON t.oid = c.conrelid
        JOIN pg_catalog.pg_namespace n
            ON n.oid = t.relnamespace
        CROSS JOIN LATERAL
            unnest(c.conkey)
            WITH ORDINALITY AS k(attnum, position)
        JOIN pg_catalog.pg_attribute a
            ON a.attrelid = t.oid
            AND a.attnum = k.attnum
        WHERE c.contype = 'p'
          AND n.nspname = 'public'
          AND t.relname = %s
        ORDER BY k.position;
    """

    with get_connection() as conn:
        with conn.cursor() as cursor:

            cursor.execute(query, (table_name,))

            return [
                row[0]
                for row in cursor.fetchall()
            ]


def get_foreign_keys(table_name):

    query = """
        SELECT
            source_column.attname,
            target_schema.nspname,
            target_table.relname,
            target_column.attname
        FROM pg_catalog.pg_constraint c
        JOIN pg_catalog.pg_class source_table
            ON source_table.oid = c.conrelid
        JOIN pg_catalog.pg_namespace source_schema
            ON source_schema.oid =
               source_table.relnamespace
        JOIN pg_catalog.pg_class target_table
            ON target_table.oid = c.confrelid
        JOIN pg_catalog.pg_namespace target_schema
            ON target_schema.oid =
               target_table.relnamespace
        CROSS JOIN LATERAL
            unnest(c.conkey, c.confkey)
            WITH ORDINALITY
            AS k(source_num, target_num, position)
        JOIN pg_catalog.pg_attribute source_column
            ON source_column.attrelid = c.conrelid
            AND source_column.attnum = k.source_num
        JOIN pg_catalog.pg_attribute target_column
            ON target_column.attrelid = c.confrelid
            AND target_column.attnum = k.target_num
        WHERE c.contype = 'f'
          AND source_schema.nspname = 'public'
          AND source_table.relname = %s
        ORDER BY c.oid, k.position;
    """

    with get_connection() as conn:
        with conn.cursor() as cursor:

            cursor.execute(query, (table_name,))

            return [
                {
                    "column": row[0],
                    "referenced_schema": row[1],
                    "referenced_table": row[2],
                    "referenced_column": row[3]
                }
                for row in cursor.fetchall()
            ]


def get_database_schema(db_id=None):

    available_tables = get_tables()

    if db_id is None:

        selected_tables = available_tables

    else:

        requested_tables = get_domain_tables(db_id)

        table_lookup = {
            table.lower(): table
            for table in available_tables
        }

        selected_tables = []
        missing_tables = []

        for table in requested_tables:

            if table.lower() in table_lookup:

                selected_tables.append(
                    table_lookup[table.lower()]
                )

            else:

                missing_tables.append(table)

        if missing_tables:

            raise ValueError(
                f"Unmapped tables for {db_id}: "
                f"{missing_tables}"
            )

    schema = {}

    for table in selected_tables:

        schema[table] = {
            "columns": get_columns(table),
            "primary_keys": get_primary_keys(table),
            "foreign_keys": get_foreign_keys(table)
        }

    return schema


def print_schema(schema):

    for table, details in schema.items():

        print(f"\nTABLE: {table}")
        print("-" * 40)

        for column in details["columns"]:

            print(
                f"  {column['name']}: "
                f"{column['type']}"
            )

        print(
            "Primary keys:",
            details["primary_keys"]
        )

        print("Foreign keys:")

        if not details["foreign_keys"]:
            print("  None declared")

        for fk in details["foreign_keys"]:

            print(
                f"  {fk['column']} -> "
                f"{fk['referenced_table']}."
                f"{fk['referenced_column']}"
            )


if __name__ == "__main__":

    db_id = "financial"

    schema = get_database_schema(db_id)

    print("SQLTRUST AI - SCHEMA EXTRACTION")
    print("=" * 50)

    print(f"Database domain: {db_id}")
    print(f"Total tables: {len(schema)}")

    print_schema(schema)