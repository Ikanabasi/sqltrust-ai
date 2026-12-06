
import os
import time
import json

from groq import Groq
from dotenv import load_dotenv

load_dotenv()

TEMPERATURE = 0.7

OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "sql": {"type": "string"}
    },
    "required": ["sql"],
    "additionalProperties": False
}


def generate_sql(prompt, seed=42):

    model = os.getenv(
        "GROQ_MODEL",
        "qwen/qwen3.8-27b"
    )

    client = Groq(
        api_key=os.environ["GROQ_API_KEY"],
        timeout=60.0,
        max_retries=0
    )

    start_time = time.perf_counter()

    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a PostgreSQL query generator. "
                    "Return a JSON object with one field "
                    "named sql containing the SQL query. "
                    "Do not include explanations."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=TEMPERATURE,
        seed=seed,
        max_completion_tokens=1024,
        response_format={
            "type": "json_schema",
            "json_schema": {
                "name": "sql_output",
                "strict": True,
                "schema": OUTPUT_SCHEMA
            }
        }
    )

    elapsed_time = time.perf_counter() - start_time

    choice = response.choices[0]
    raw_output = choice.message.content or ""

    try:
        parsed = json.loads(raw_output)
        sql = parsed["sql"].strip()

    except (
        json.JSONDecodeError,
        KeyError,
        TypeError,
        AttributeError
    ):
        sql = ""

    usage = response.usage

    return {
        "model": model,
        "provider": "groq",
        "temperature": TEMPERATURE,
        "seed": seed,
        "raw_output": raw_output,
        "sql": sql,
        "done_reason": choice.finish_reason,
        "generation_time_seconds": round(
            elapsed_time, 3
        ),
        "prompt_tokens": getattr(
            usage, "prompt_tokens", None
        ),
        "completion_tokens": getattr(
            usage, "completion_tokens", None
        )
    }
