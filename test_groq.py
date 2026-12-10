
import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

client = Groq(
    api_key=os.environ["GROQ_API_KEY"],
    max_retries=0,
    timeout=30.0
)

response = client.chat.completions.create(
    model=os.environ["GROQ_MODEL"],
    messages=[
        {
            "role": "system",
            "content": "You are a PostgreSQL expert. Return only SQL."
        },
        {
            "role": "user",
            "content": """
            Database table: schools

            Generate a PostgreSQL query to answer:
            How many schools are in the database?
            """
        }
    ],
    temperature=0.7,
    max_completion_tokens=1024
)

print("Groq connection successful!")
print("Model:", response.model)
print("Generated SQL:")
print(response.choices[0].message.content)
