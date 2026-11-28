import json

from pathlib import Path

from src.agreement.agreement_scorer import (
    calculate_agreement
)

from src.agreement.abstention import (
    make_decision,
    VALID_THRESHOLDS
)


PROJECT_ROOT = Path(
    __file__
).resolve().parents[2]


INPUT_DIR = (
    PROJECT_ROOT
    / "results"
    / "execution"
)


OUTPUT_DIR = (
    PROJECT_ROOT
    / "results"
    / "agreement"
)


OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)


def analyze_agreement(record):

    agreement = calculate_agreement(
        record["candidates"]
    )

    decisions = []

    for threshold in VALID_THRESHOLDS:

        decision = make_decision(
            agreement,
            threshold
        )

        decisions.append(decision)

    return {
        **record,
        "agreement": agreement,
        "threshold_decisions": decisions
    }


if __name__ == "__main__":

    input_file = (
        INPUT_DIR / "question_1471.json"
    )

    with input_file.open(
        encoding="utf-8"
    ) as file:

        record = json.load(file)

    result = analyze_agreement(record)

    agreement = result["agreement"]

    print("SQLTRUST AI - AGREEMENT ANALYSIS")
    print("=" * 60)

    print("Question:", record["question"])

    print("Database:", record["db_id"])

    print("\nCANDIDATE SUMMARY")
    print("-" * 60)

    print(
        "Total candidates:",
        agreement["total_candidates"]
    )

    print(
        "Successful candidates:",
        agreement["successful_candidates"]
    )

    print(
        "Failed candidates:",
        agreement["failed_candidates"]
    )

    print("\nRESULT GROUPS")
    print("-" * 60)

    for index, group in enumerate(
        agreement["groups"],
        start=1
    ):

        print(f"\nGroup {index}")

        print(
            "Candidates:",
            group["candidate_ids"]
        )

        print(
            "Group size:",
            group["size"]
        )

        print(
            "Fingerprint:",
            group["fingerprint"][:16]
        )

    print("\nAGREEMENT SUMMARY")
    print("-" * 60)

    print(
        "Largest group:",
        agreement["largest_group_size"]
    )

    print(
        f"Agreement score: "
        f"{agreement['agreement_score']:.0%}"
    )

    print(
        "Tied groups:",
        agreement["is_tied"]
    )

    print("\nTHRESHOLD EVALUATION")
    print("-" * 60)

    for decision in result["threshold_decisions"]:

        print(
            f"{decision['threshold']:.0%} | "
            f"{decision['decision']:10} | "
            f"{decision['reason']}"
        )

        if decision["decision"] == "ACCEPTED":

            selected = next(
                candidate
                for candidate in record["candidates"]
                if candidate["candidate_id"]
                == decision["selected_candidate_id"]
            )

            print(
                "Selected SQL:",
                selected["sql"]
            )

            print(
                "Answer:",
                selected["execution"]["rows"]
            )

    output_file = (
        OUTPUT_DIR
        / f"question_{record['question_id']}.json"
    )

    with output_file.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            result,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\nSaved results:", output_file)