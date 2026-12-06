
import os

import psycopg
from dotenv import load_dotenv

load_dotenv()


def get_connection():

    mode = os.getenv(
        "DB_MODE",
        "local"
    ).strip().lower()

    if mode == "cloud":

        return psycopg.connect(
            host=os.environ["CLOUD_DB_HOST"],
            port=os.getenv("CLOUD_DB_PORT", "5432"),
            dbname=os.environ["CLOUD_DB_NAME"],
            user=os.environ["CLOUD_DB_USER"],
            password=os.environ["CLOUD_DB_PASSWORD"],
            sslmode="require",
            connect_timeout=10,
            options=(
                "-c default_transaction_read_only=on "
                "-c statement_timeout=10000"
            )
        )

    elif mode == "local":

        return psycopg.connect(
            host=os.getenv("DB_HOST"),
            port=os.getenv("DB_PORT", "5432"),
            dbname=os.getenv("DB_NAME"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            connect_timeout=10
        )

    else:

        raise ValueError(
            f"Unsupported database mode: {mode}"
        )


if __name__ == "__main__":

    with get_connection() as conn:

        with conn.cursor() as cursor:

            cursor.execute("""
                SELECT
                    current_database(),
                    current_user,
                    current_setting(
                        'transaction_read_only'
                    );
            """)

            database, user, read_only = cursor.fetchone()

            print("Database connection successful")
            print(f"Database: {database}")
            print(f"Connected user: {user}")
            print(f"Read-only mode: {read_only}")
