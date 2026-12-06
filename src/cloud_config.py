
import os

from dotenv import load_dotenv

load_dotenv()


def is_cloud_mode():
    return os.getenv(
        "DB_MODE", "local"
    ).strip().lower() == "cloud"


CLOUD_ALLOWED_DOMAINS = [
    "california_schools"
]


def available_domains():

    if is_cloud_mode():
        return CLOUD_ALLOWED_DOMAINS.copy()

    from src.database.benchmark_loader import (
        get_database_ids
    )

    return get_database_ids()


def model_label():

    provider = os.getenv(
        "LLM_PROVIDER", "ollama"
    ).strip().lower()

    if provider == "groq":
        return (
            os.getenv("GROQ_MODEL", "Qwen")
            + " · Groq Cloud"
        )

    return (
        os.getenv("MODEL_NAME", "qwen2.5-coder:3b")
        + " · Ollama"
    )
