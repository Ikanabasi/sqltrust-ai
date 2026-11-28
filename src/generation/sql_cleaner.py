import re


def clean_sql(raw_output):

    text = raw_output.strip()

    pattern = r"```(?:sql|postgresql)?\s*(.*?)\s*```"

    matches = re.findall(
        pattern,
        text,
        flags=re.DOTALL | re.IGNORECASE
    )

    if len(matches) == 1:

        fenced_sql = matches[0].strip()

        if re.fullmatch(
            pattern,
            text,
            flags=re.DOTALL | re.IGNORECASE
        ):

            return fenced_sql

    return text