from src.database.benchmark_loader import (
    get_database_ids
)

from src.database.schema_extractor import (
    get_database_schema
)


def calculate_statistics(db_id):

    schema = get_database_schema(db_id)

    return {
        "database": db_id,
        "tables": len(schema),

        "columns": sum(
            len(table["columns"])
            for table in schema.values()
        ),

        "primary_key_columns": sum(
            len(table["primary_keys"])
            for table in schema.values()
        ),

        "foreign_key_mappings": sum(
            len(table["foreign_keys"])
            for table in schema.values()
        )
    }


if __name__ == "__main__":

    print("BIRD DATABASE SCHEMA STATISTICS")
    print("=" * 85)

    print(
        f"{'Database':30}"
        f"{'Tables':>8}"
        f"{'Columns':>10}"
        f"{'PK Cols':>10}"
        f"{'FK Maps':>10}"
    )

    print("-" * 85)

    successful = 0
    failed = 0

    for db_id in get_database_ids():

        try:

            stats = calculate_statistics(db_id)

            print(
                f"{stats['database']:30}"
                f"{stats['tables']:>8}"
                f"{stats['columns']:>10}"
                f"{stats['primary_key_columns']:>10}"
                f"{stats['foreign_key_mappings']:>10}"
            )

            successful += 1

        except Exception as error:

            print(f"{db_id}: ERROR - {error}")

            failed += 1

    print("-" * 85)

    print(f"Successful domains: {successful}")
    print(f"Failed domains: {failed}")