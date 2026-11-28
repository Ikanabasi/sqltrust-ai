import json


def freeze_value(value):

    if isinstance(value, list):

        return tuple(
            freeze_value(item)
            for item in value
        )

    if isinstance(value, dict):

        return tuple(
            (key, freeze_value(item))
            for key, item in sorted(value.items())
        )

    return value


def benchmark_match(predicted_rows, reference_rows):

    predicted = {
        freeze_value(row)
        for row in predicted_rows
    }

    reference = {
        freeze_value(row)
        for row in reference_rows
    }

    return predicted == reference