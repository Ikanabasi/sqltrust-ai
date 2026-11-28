VALID_THRESHOLDS = (
    0.4,
    0.6,
    0.8,
    1.0
)


def make_decision(
    agreement_result,
    threshold=0.8
):

    if threshold not in VALID_THRESHOLDS:

        raise ValueError(
            f"Invalid threshold: {threshold}"
        )

    score = agreement_result["agreement_score"]

    result = {
        "threshold": threshold,
        "agreement_score": score,
        "decision": None,
        "reason": None,
        "selected_candidate_id": None
    }

    # RULE 1: No successful candidates

    if (
        agreement_result["successful_candidates"]
        == 0
    ):

        result["decision"] = "ABSTAINED"

        result["reason"] = "NO_VALID_CANDIDATES"

        return result

    # RULE 2: Largest result groups are tied

    if agreement_result["is_tied"]:

        result["decision"] = "ABSTAINED"

        result["reason"] = "TIED_RESULT_GROUPS"

        return result

    # RULE 3: Agreement below threshold

    if score < threshold:

        result["decision"] = "ABSTAINED"

        result["reason"] = (
            "INSUFFICIENT_AGREEMENT"
        )

        return result

    # RULE 4: Accept the selected answer

    result["decision"] = "ACCEPTED"

    result["reason"] = "THRESHOLD_SATISFIED"

    result["selected_candidate_id"] = (
        agreement_result["selected_candidate_id"]
    )

    return result