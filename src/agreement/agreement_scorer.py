from collections import defaultdict


EXPECTED_CANDIDATES = 5


def calculate_agreement(candidates):

    if len(candidates) != EXPECTED_CANDIDATES:

        raise ValueError(
            "Exactly five candidates are required."
        )

    candidate_ids = {
        candidate["candidate_id"]
        for candidate in candidates
    }

    if candidate_ids != set(range(1, 6)):

        raise ValueError(
            "Candidate IDs must be 1 through 5."
        )

    groups = defaultdict(list)

    failed_candidates = []

    # STEP 1: Group successful execution results

    for candidate in candidates:

        execution = candidate.get(
            "execution", {}
        )

        fingerprint = execution.get(
            "fingerprint"
        )

        if (
            execution.get("status") == "SUCCESS"
            and fingerprint
        ):

            groups[fingerprint].append(
                candidate["candidate_id"]
            )

        else:

            failed_candidates.append(
                candidate["candidate_id"]
            )

    # STEP 2: Handle cases with no valid results

    if not groups:

        return {
            "total_candidates": EXPECTED_CANDIDATES,
            "successful_candidates": 0,
            "failed_candidates": failed_candidates,
            "groups": [],
            "largest_group_size": 0,
            "agreement_score": 0.0,
            "is_tied": False,
            "selected_candidate_id": None
        }

    # STEP 3: Sort groups by size and candidate order

    result_groups = []

    for fingerprint, members in groups.items():

        result_groups.append({
            "fingerprint": fingerprint,
            "candidate_ids": sorted(members),
            "size": len(members)
        })

    result_groups.sort(
        key=lambda group: (
            -group["size"],
            group["candidate_ids"][0]
        )
    )

    largest_group = result_groups[0]

    largest_size = largest_group["size"]

    # STEP 4: Detect tied largest groups

    tied_groups = [
        group
        for group in result_groups
        if group["size"] == largest_size
    ]

    is_tied = len(tied_groups) > 1

    # STEP 5: Calculate agreement score

    agreement_score = (
        largest_size / EXPECTED_CANDIDATES
    )

    # STEP 6: Select earliest candidate
    # from the winning group

    selected_candidate_id = (
        largest_group["candidate_ids"][0]
    )

    return {
        "total_candidates": EXPECTED_CANDIDATES,

        "successful_candidates": sum(
            group["size"]
            for group in result_groups
        ),

        "failed_candidates": failed_candidates,

        "groups": result_groups,

        "largest_group_size": largest_size,

        "agreement_score": agreement_score,

        "is_tied": is_tied,

        "selected_candidate_id": selected_candidate_id
    }