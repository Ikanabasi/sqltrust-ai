import os
import time

import ollama

from dotenv import load_dotenv

load_dotenv()

MODEL_NAME = os.getenv(
    "MODEL_NAME",
    "qwen3:4b"
)

OLLAMA_HOST = os.getenv(
    "OLLAMA_HOST",
    "http://localhost:11434"
)

TEMPERATURE = 0.7

client = ollama.Client(
    host=OLLAMA_HOST,
    timeout=180
)


def generate_sql(prompt, seed=42):

    start_time = time.perf_counter()

    response = client.chat(
        model=MODEL_NAME,
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        think=False,
        options={
            "temperature": TEMPERATURE,
            "seed": seed,
            "num_ctx": 8192,
            "num_predict": 512
        }
    )

    elapsed_time = (
        time.perf_counter() - start_time
    )

    raw_output = response.message.content or ""

    return {
        "model": MODEL_NAME,
        "temperature": TEMPERATURE,
        "seed": seed,
        "raw_output": raw_output.strip(),
        "generation_time_seconds": round(
            elapsed_time, 3
        ),
        "prompt_tokens": response.prompt_eval_count,
        "completion_tokens": response.eval_count
    }