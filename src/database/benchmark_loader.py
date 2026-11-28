import json
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = (
    PROJECT_ROOT
    / "data"
    / "minidev_0703"
    / "minidev"
    / "MINIDEV"
)

TABLES_FILE = DATA_DIR / "dev_tables.json"

QUESTIONS_FILE = (
    DATA_DIR / "mini_dev_postgresql.json"
)

GOLD_FILE = (
    DATA_DIR / "mini_dev_postgresql_gold.sql"
)


def load_table_metadata():

    with TABLES_FILE.open(
        encoding="utf-8"
    ) as file:

        return json.load(file)


def load_questions():

    with QUESTIONS_FILE.open(
        encoding="utf-8"
    ) as file:

        return json.load(file)


def get_database_ids():

    metadata = load_table_metadata()

    return sorted({
        item["db_id"]
        for item in metadata
    })

def get_domain_metadata(db_id):

    for item in load_table_metadata():

        if item["db_id"] == db_id:
            return item

    raise ValueError(
        f"Unknown database domain: {db_id}"
    )


def get_domain_tables(db_id):

    metadata = get_domain_metadata(db_id)

    return metadata["table_names_original"]

if __name__ == "__main__":

    metadata = load_table_metadata()
    questions = load_questions()

    print("BIRD BENCHMARK INSPECTION")
    print("=" * 50)

    print("\nTotal database domains:")
    print(len(get_database_ids()))

    print("\nTotal benchmark questions:")
    print(len(questions))

    print("\nAvailable database domains:")

    for db_id in get_database_ids():
        print(f" - {db_id}")

    print("\nMetadata structure:")
    print(list(metadata[0].keys()))

    print("\nQuestion structure:")
    print(list(questions[0].keys()))

    print("\nSample benchmark question:")

    sample = questions[0]

    for key, value in sample.items():

        print(f"{key}: {value}")