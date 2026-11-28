from src.agreement.agreement_scorer import (
    calculate_agreement
)

from src.agreement.abstention import (
    make_decision
)


def build_decision(
    method,
    candidate=None,
    reason=None,
    accepted=False
):

    return {
        "method": method,

        "decision": (
            "ACCEPTED"
            if accepted
            else "ABSTAINED"
        ),

        "selected_candidate_id": (
            candidate["candidate_id"]
            if candidate is not None
            else None
        ),

        "correct": (
            candidate.get("correct", False)
            if accepted and candidate is not None
            else None
        ),

        "reason": reason
    }


def condition_a(first_candidate):

    execution = first_candidate[
        "baseline_execution"
    ]

    if execution["status"] in (
        "POLICY_REJECTED",
        "DOMAIN_REJECTED",
        "SECURITY_REJECTED"
    ):

        return build_decision(
            method="A",
            reason=execution["status"]
        )

    return {
        "method": "A",
        "decision": "ACCEPTED",
        "selected_candidate_id": 1,
        "correct": first_candidate.get(
            "baseline_correct", False
        ),
        "reason": execution["status"]
    }


def condition_b(candidates):

    ordered = sorted(
        candidates,
        key=lambda c: c["candidate_id"]
    )

    for candidate in ordered:

        if (
            candidate["validation"]["valid"]

            and candidate["execution"]["status"]
            == "SUCCESS"
        ):

            return build_decision(
                method="B",
                candidate=candidate,
                reason="FIRST_VALID_QUERY",
                accepted=True
            )

    return build_decision(
        method="B",
        reason="NO_VALID_CANDIDATES"
    )


def condition_c(candidates):

    agreement = calculate_agreement(
        candidates
    )

    selected_id = agreement[
        "selected_candidate_id"
    ]

    if selected_id is None:

        return build_decision(
            method="C",
            reason="NO_VALID_CANDIDATES"
        )

    selected = next(
        candidate
        for candidate in candidates
        if candidate["candidate_id"] == selected_id
    )

    return build_decision(
        method="C",
        candidate=selected,
        reason="MAJORITY_SELECTION",
        accepted=True
    )


def condition_d(candidates, threshold):

    agreement = calculate_agreement(
        candidates
    )

    decision = make_decision(
        agreement,
        threshold
    )

    selected_id = decision[
        "selected_candidate_id"
    ]

    if decision["decision"] == "ABSTAINED":

        return {
            **decision,
            "method": "D",
            "correct": None
        }

    selected = next(
        candidate
        for candidate in candidates
        if candidate["candidate_id"] == selected_id
    )

    return {
        **decision,
        "method": "D",
        "correct": selected.get("correct", False)
    }