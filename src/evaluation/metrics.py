def calculate_metrics(decisions):

    total = len(decisions)

    accepted = sum(
        decision["decision"] == "ACCEPTED"
        for decision in decisions
    )

    correct = sum(
        decision["decision"] == "ACCEPTED"
        and decision["correct"] is True
        for decision in decisions
    )

    incorrect = accepted - correct

    abstained = total - accepted

    return {
        "total_questions": total,

        "accepted_answers": accepted,

        "correct_answers": correct,

        "incorrect_answers": incorrect,

        "abstained_questions": abstained,

        "accuracy": (
            correct / accepted
            if accepted else None
        ),

        "coverage": (
            accepted / total
            if total else None
        ),

        "correct_answer_yield": (
            correct / total
            if total else None
        )
    }