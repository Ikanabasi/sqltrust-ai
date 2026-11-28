import ollama

MODEL_NAME = "qwen3:4b"


def generate_sql(prompt: str) -> str:
    response = ollama.chat(
        model=MODEL_NAME,
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        think=False,
        options={
            "temperature": 0.7
        }
    )

    return response.message.content.strip()


if __name__ == "__main__":

    prompt = """
    You are a PostgreSQL expert.

    Database schema:

    customers(customer_id, customer_name)
    orders(order_id, customer_id, amount)

    orders.customer_id references
    customers.customer_id.

    Question:
    What is the total order amount for each
    customer who has placed an order?

    Return only the SQL query.
    """

    print("Model:", MODEL_NAME)
    print("\nGenerating SQL...\n")

    sql = generate_sql(prompt)

    print("Generated SQL:")
    print(sql)