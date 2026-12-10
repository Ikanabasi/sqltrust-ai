
import os
import time
import json

import ollama
from dotenv import load_dotenv

load_dotenv()

MODEL_NAME = os.getenv(
    "MODEL_NAME",
    "qwen2.5-coder:3b"
)

OLLAMA_HOST = os.getenv(
    "OLLAMA_HOST",
    "http://localhost:11434"
)

TEMPERATURE = float(
    os.getenv("LLM_TEMPERATURE", "0.7")
)

client = ollama.Client(
    host=OLLAMA_HOST,
    timeout=180
)

OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "sql": {
            "type": "string"
        }
    },
    "required": ["sql"],
    "additionalProperties": False
}


def generate_sql(prompt, seed=42):

    start_time = time.perf_counter()

    extra_options = {}

    # Disable extended reasoning for Qwen3.
    if MODEL_NAME.lower().startswith("qwen3:"):
        extra_options["think"] = False

    response = client.chat(
        model=MODEL_NAME,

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

        format=OUTPUT_SCHEMA,

        options={
            "temperature": TEMPERATURE,
            "seed": seed,
            "num_ctx": 8192,
            "num_predict": 512
        },

        **extra_options
    )

    elapsed_time = (
        time.perf_counter() - start_time
    )

    raw_output = response.message.content or ""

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

    return {
        "model": MODEL_NAME,
        "temperature": TEMPERATURE,
        "seed": seed,
        "raw_output": raw_output,
        "sql": sql,

        "done_reason": getattr(
            response,
            "done_reason",
            None
        ),

        "generation_time_seconds": round(
            elapsed_time, 3
        ),

        "prompt_tokens": response.prompt_eval_count,
        "completion_tokens": response.eval_count
    }
