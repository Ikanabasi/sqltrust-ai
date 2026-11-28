import os

import psycopg
from dotenv import load_dotenv

load_dotenv()


def get_connection():

    return psycopg.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        connect_timeout=10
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