import pytest

from src.agreement.agreement_scorer import (
    calculate_agreement
)

from src.agreement.abstention import (
    make_decision
)


def build_candidates(fingerprints):

    candidates = []

    for index, fingerprint in enumerate(
        fingerprints,
        start=1
    ):

        candidates.append({
            "candidate_id": index,

            "execution": {
                "status": (
                    "SUCCESS"
                    if fingerprint is not None
                    else "EXECUTION_FAILED"
                ),

                "fingerprint": fingerprint
            }
        })

    return candidates


@pytest.mark.parametrize(
    "fingerprints, expected_score",
    [
        (["A", "A", "A", "A", "A"], 1.0),

        (["A", "A", "A", "A", "B"], 0.8),

        (["A", "A", "A", "B", "C"], 0.6),

        (["A", "A", "B", "C", None], 0.4),

        (["A", "B", "C", "D", "E"], 0.2),

        ([None, None, None, None, None], 0.0)
    ]
)
def test_agreement_scores(
    fingerprints,
    expected_score
):

    candidates = build_candidates(
        fingerprints
    )

    result = calculate_agreement(
        candidates
    )

    assert (
        result["agreement_score"]
        == expected_score
    )


def test_failed_candidates_remain_in_denominator():

    candidates = build_candidates(
        ["A", "A", "A", None, None]
    )

    result = calculate_agreement(
        candidates
    )

    assert result["agreement_score"] == 0.6


def test_tied_groups():

    candidates = build_candidates(
        ["A", "A", "B", "B", None]
    )

    result = calculate_agreement(
        candidates
    )

    assert result["is_tied"] is True


def test_earliest_candidate_selection():

    candidates = build_candidates(
        ["B", "A", "A", "A", "B"]
    )

    result = calculate_agreement(
        candidates
    )

    assert result["selected_candidate_id"] == 2


@pytest.mark.parametrize(
    "fingerprints, threshold, expected_decision",
    [
        (
            ["A", "A", "A", "A", "B"],
            0.8,
            "ACCEPTED"
        ),

        (
            ["A", "A", "A", "B", "C"],
            0.8,
            "ABSTAINED"
        ),

        (
            ["A", "A", "A", "B", "C"],
            0.6,
            "ACCEPTED"
        ),

        (
            ["A", "A", "B", "B", None],
            0.4,
            "ABSTAINED"
        ),

        (
            [None, None, None, None, None],
            0.4,
            "ABSTAINED"
        ),

        (
            ["A", "A", "A", "A", "A"],
            1.0,
            "ACCEPTED"
        ),

        (
            ["A", "A", "A", "A", None],
            1.0,
            "ABSTAINED"
        )
    ]
)
def test_abstention_decisions(
    fingerprints,
    threshold,
    expected_decision
):

    candidates = build_candidates(
        fingerprints
    )

    agreement = calculate_agreement(
        candidates
    )

    decision = make_decision(
        agreement,
        threshold
    )

    assert (
        decision["decision"]
        == expected_decision
    )


def test_invalid_threshold():

    candidates = build_candidates(
        ["A", "A", "A", "A", "A"]
    )

    agreement = calculate_agreement(
        candidates
    )

    with pytest.raises(ValueError):

        make_decision(agreement, 0.75)


def test_invalid_candidate_count():

    candidates = build_candidates(
        ["A", "A", "B"]
    )

    with pytest.raises(ValueError):

        calculate_agreement(candidates)