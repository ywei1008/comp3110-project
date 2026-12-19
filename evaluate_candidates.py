
import argparse
import xml.etree.ElementTree as ET

from normalization_diff import compare
from candidate_list import generate_candidates


# --------------------------------------------------
# 1. LOAD XML GROUND TRUTH
# --------------------------------------------------

def load_ground_truth(xml_file, version="2"):
    """
    Load original-to-new line mappings from the XML file.

    A NEW value of -1 means that the original line was deleted.
    """

    tree = ET.parse(xml_file)
    root = tree.getroot()

    ground_truth = {}

    for version_element in root.iter():
        if version_element.tag.upper() != "VERSION":
            continue

        version_number = (
            version_element.attrib.get("NUMBER")
            or version_element.attrib.get("number")
        )

        if str(version_number) != str(version):
            continue

        for location in version_element.iter():
            if location.tag.upper() != "LOCATION":
                continue

            attributes = {
                key.upper(): value
                for key, value in location.attrib.items()
            }

            if "ORIG" not in attributes or "NEW" not in attributes:
                continue

            old_number = int(attributes["ORIG"])
            new_number = int(attributes["NEW"])

            ground_truth[old_number] = new_number

        break

    return ground_truth


# --------------------------------------------------
# 2. CONFLICT RESOLUTION
# --------------------------------------------------

def resolve_conflicts(predictions, threshold=0.50):
    """
    Resolve competing line mappings using textual similarity.

    Rules:
    - Similarity must meet the threshold.
    - An old line can receive only one new-line mapping.
    - A new line can be assigned only once.
    - If a new line is already assigned, try the next-best
      candidate for the old line.
    """

    possible_matches = []

    # Collect every candidate that exceeds the threshold.
    for old_number, prediction in predictions.items():

        for candidate in prediction["candidates"]:

            similarity = candidate["combined_similarity"]

            if similarity >= threshold:

                possible_matches.append({
                    "old_line": old_number,
                    "new_line": candidate["new_line"],
                    "similarity": similarity
                })

    # Process strongest candidate mappings first.
    possible_matches.sort(
        key=lambda item: item["similarity"],
        reverse=True
    )

    accepted = {}
    used_new_lines = set()

    # Assign the strongest available mappings.
    for match in possible_matches:

        old_number = match["old_line"]
        new_number = match["new_line"]

        # An old line can only be assigned once.
        if old_number in accepted:
            continue

        # If this new line is already used, try another candidate.
        if new_number in used_new_lines:
            continue

        accepted[old_number] = {
            "new_line": new_number,
            "similarity": match["similarity"]
        }

        used_new_lines.add(new_number)

    # Record lines that could not be mapped.
    rejected = {}

    for old_number, prediction in predictions.items():

        if old_number not in accepted:

            candidates = prediction["candidates"]

            if not candidates:
                rejected[old_number] = "No candidates available"

            else:
                rejected[old_number] = (
                    "No available candidate exceeded the threshold "
                    "or all suitable candidates were already assigned"
                )

    return accepted, rejected


# --------------------------------------------------
# 3. MAIN EVALUATION FUNCTION
# --------------------------------------------------

def evaluate(
    old_file,
    new_file,
    xml_file,
    version="2",
    k=15,
    threshold=0.50
):

    print("\nLoading source files...")

    with open(old_file, encoding="utf-8-sig") as f:
        old_lines = [line.strip() for line in f.readlines()]

    with open(new_file, encoding="utf-8-sig") as f:
        new_lines = [line.strip() for line in f.readlines()]

    print("Comparing files...")

    matched, old_left, new_left = compare(
        old_file,
        new_file
    )

    print("Unchanged lines:", len(matched))
    print("Unmatched old lines:", len(old_left))
    print("Unmatched new lines:", len(new_left))

    print("\nGenerating candidates...")

    predictions = generate_candidates(
        old_left,
        new_left,
        old_lines,
        new_lines,
        k=k,
        window=2
    )

    print("\nLoading XML ground truth...")

    ground_truth = load_ground_truth(
        xml_file,
        version
    )

    old_unmatched_numbers = {
        number for number, text in old_left
    }

    new_unmatched_numbers = {
        number for number, text in new_left
    }

    # --------------------------------------------------
    # 4. PREPARE GROUND-TRUTH MAPPINGS
    # --------------------------------------------------

    deleted = 0
    not_tested = 0
    unavailable = 0
    eligible = 0

    eligible_ground_truth = {}

    for old_number, expected_new in ground_truth.items():

        # Lines already identified as unchanged are not tested.
        if old_number not in old_unmatched_numbers:
            not_tested += 1
            continue

        # Deleted lines do not require a candidate mapping.
        if expected_new == -1:
            deleted += 1
            continue

        # The expected new line must be unmatched.
        if expected_new not in new_unmatched_numbers:
            unavailable += 1
            continue

        # Check whether the expected line exists in the candidate list.
        prediction = predictions.get(old_number)

        if prediction is None:
            unavailable += 1
            continue

        candidate_numbers = {
            candidate["new_line"]
            for candidate in prediction["candidates"]
        }

        if expected_new not in candidate_numbers:
            unavailable += 1
            continue

        eligible_ground_truth[old_number] = expected_new
        eligible += 1

    print("\n========== FINAL SUMMARY ==========")

    print("Unchanged mappings / not tested:", not_tested)
    print("Deleted lines:", deleted)
    print("Targets outside candidate pool:", unavailable)
    print("Eligible mappings:", eligible)

    # --------------------------------------------------
    # 5. CANDIDATE RANKING EVALUATION
    # --------------------------------------------------

    if eligible > 0:

        top1 = 0
        top5 = 0
        topk = 0
        reciprocal_rank = 0.0

        print("\n========== GROUND TRUTH CANDIDATES ==========")

        for old_number, expected_new in eligible_ground_truth.items():

            prediction = predictions[old_number]

            ranked_candidates = sorted(
                prediction["candidates"],
                key=lambda item: item["combined_similarity"],
                reverse=True
            )

            candidate_rank = None

            print(f"\nOld line: {old_number}")
            print(f"Expected new line: {expected_new}")

            for rank, candidate in enumerate(
                ranked_candidates,
                start=1
            ):

                new_number = candidate["new_line"]
                similarity = candidate["combined_similarity"]

                if rank <= k:
                    print(
                        f"New line: {new_number} | "
                        f"Similarity: {similarity:.4f}"
                    )

                if new_number == expected_new:
                    candidate_rank = rank

            if candidate_rank is not None:

                print("Expected candidate rank:", candidate_rank)

                if candidate_rank == 1:
                    top1 += 1

                if candidate_rank <= 5:
                    top5 += 1

                if candidate_rank <= k:
                    topk += 1

                reciprocal_rank += 1.0 / candidate_rank

            else:
                print("Expected candidate was not found.")

        # --------------------------------------------------
        # 6. CONFLICT RESOLUTION EVALUATION
        # --------------------------------------------------

        accepted, rejected = resolve_conflicts(
            predictions,
            threshold
        )

        correct_resolutions = 0
        incorrect_resolutions = 0
        unevaluated_resolutions = 0

        for old_number, result in accepted.items():

            predicted_new = result["new_line"]

            # Only evaluate mappings with eligible ground truth.
            if old_number not in eligible_ground_truth:
                unevaluated_resolutions += 1
                continue

            expected_new = eligible_ground_truth[old_number]

            if predicted_new == expected_new:
                correct_resolutions += 1
            else:
                incorrect_resolutions += 1

        evaluated_resolutions = (
            correct_resolutions + incorrect_resolutions
        )

        if evaluated_resolutions > 0:
            resolution_precision = (
                correct_resolutions / evaluated_resolutions
            )
        else:
            resolution_precision = 0.0

        # --------------------------------------------------
        # 7. PRINT RESULTS
        # --------------------------------------------------

        print("\nCandidate ranking metrics:")

        print(
            f"Top-1 accuracy: "
            f"{top1 / eligible:.2%}"
        )

        print(
            f"Top-5 accuracy: "
            f"{top5 / eligible:.2%}"
        )

        print(
            f"Top-{k} accuracy: "
            f"{topk / eligible:.2%}"
        )

        print(
            f"MRR: {reciprocal_rank / eligible:.4f}"
        )

        print("\nConflict resolution metrics:")

        print("Accepted mappings:", len(accepted))
        print("Rejected mappings:", len(rejected))

        print("Correct resolutions:", correct_resolutions)
        print("Incorrect resolutions:", incorrect_resolutions)
        print("Unevaluated resolutions:", unevaluated_resolutions)

        print(
            f"Resolution precision: "
            f"{resolution_precision:.2%}"
        )

        print("\nAccepted mappings:")

        for old_number, result in accepted.items():

            print(
                f"Old line {old_number} -> "
                f"New line {result['new_line']} | "
                f"Similarity: {result['similarity']:.4f}"
            )

    else:

        print("\nNo eligible mappings to evaluate.")

        accepted, rejected = resolve_conflicts(
            predictions,
            threshold
        )

        print("\nConflict resolution metrics:")
        print("Accepted mappings:", len(accepted))
        print("Rejected mappings:", len(rejected))


    print("\n====================================")


# --------------------------------------------------
# 8. COMMAND-LINE ARGUMENTS
# --------------------------------------------------

if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Evaluate line matching and conflict resolution."
    )

    parser.add_argument(
        "old_file",
        help="Path to the original file"
    )

    parser.add_argument(
        "new_file",
        help="Path to the modified file"
    )

    parser.add_argument(
        "xml_file",
        help="Path to the XML ground-truth file"
    )

    parser.add_argument(
        "--version",
        default="2",
        help="XML version number (default: 2)"
    )

    parser.add_argument(
        "-k",
        type=int,
        default=15,
        help="Number of candidates to evaluate (default: 15)"
    )

    parser.add_argument(
        "--threshold",
        type=float,
        default=0.50,
        help="Minimum textual similarity threshold (default: 0.50)"
    )

    args = parser.parse_args()

    if args.k < 1:
        parser.error("-k must be at least 1")

    if not 0 <= args.threshold <= 1:
        parser.error("--threshold must be between 0 and 1")

    evaluate(
        args.old_file,
        args.new_file,
        args.xml_file,
        args.version,
        args.k,
        args.threshold
    )
