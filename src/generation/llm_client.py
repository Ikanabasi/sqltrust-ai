
import os

from dotenv import load_dotenv

load_dotenv()


def generate_sql(prompt, seed=42):

    provider = os.getenv(
        "LLM_PROVIDER",
        "ollama"
    ).strip().lower()

    if provider == "groq":

        from src.generation.groq_client import (
            generate_sql as groq_generate
        )

        return groq_generate(
            prompt,
            seed=seed
        )

    elif provider == "ollama":

        from src.generation.ollama_client import (
            generate_sql as ollama_generate
        )

        return ollama_generate(
            prompt,
            seed=seed
        )

    else:

        raise ValueError(
            f"Unsupported LLM provider: {provider}"
        )
