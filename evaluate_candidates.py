
import argparse
import xml.etree.ElementTree as ET

from normalization_diff import compare
from candidate_list import generate_candidates


# --------------------------------------------------
# 1. LOAD GROUND TRUTH FROM XML
# --------------------------------------------------

def load_ground_truth(xml_file, version="2"):
    """Read expected line mappings from XML."""

    tree = ET.parse(xml_file)
    root = tree.getroot()

    version_element = None

    for element in root.iter():
        attributes = {
            key.lower(): value
            for key, value in element.attrib.items()
        }

        if (
            element.tag.lower() == "version"
            and attributes.get("number") == str(version)
        ):
            version_element = element
            break

    if version_element is None:
        raise ValueError(
            f"Version {version} not found in {xml_file}"
        )

    mappings = {}

    for location in version_element.iter():
        if location.tag.lower() != "location":
            continue

        attributes = {
            key.lower(): value
            for key, value in location.attrib.items()
        }

        old_line = int(attributes["orig"])
        new_line = int(attributes["new"])

        mappings[old_line] = new_line

    return mappings


# --------------------------------------------------
# 2. CONFLICT RESOLUTION
# --------------------------------------------------

def resolve_conflicts(predictions, threshold=0.50):
    """
    Resolve competing line mappings using textual similarity.

    Each old line and new line can participate in at most
    one accepted mapping.
    """

    possible_matches = []

    for old_number, prediction in predictions.items():

        candidates = prediction["candidates"]

        if not candidates:
            continue

        ranked_candidates = sorted(
            candidates,
            key=lambda item: item["combined_similarity"],
            reverse=True
        )

        best_candidate = ranked_candidates[0]

        if best_candidate["combined_similarity"] < threshold:
            continue

        possible_matches.append({
            "old_line": old_number,
            "new_line": best_candidate["new_line"],
            "similarity": best_candidate["combined_similarity"]
        })

    # Process strongest matches first.
    possible_matches.sort(
        key=lambda item: item["similarity"],
        reverse=True
    )

    accepted = {}
    used_new_lines = set()
    rejected = {}

    for match in possible_matches:

        old_number = match["old_line"]
        new_number = match["new_line"]

        if new_number in used_new_lines:
            rejected[old_number] = (
                f"New line {new_number} already assigned"
            )
            continue

        accepted[old_number] = {
            "new_line": new_number,
            "similarity": match["similarity"]
        }

        used_new_lines.add(new_number)

    # Record lines without an accepted mapping.
    for old_number, prediction in predictions.items():

        if old_number not in accepted and old_number not in rejected:

            candidates = prediction["candidates"]

            if not candidates:
                rejected[old_number] = "No candidates available"
            else:
                rejected[old_number] = (
                    "No candidate exceeded the threshold"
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

    deleted = 0
    not_tested = 0
    unavailable = 0

    top1 = 0
    top5 = 0
    topk = 0

    reciprocal_rank = 0.0
    eligible = 0

    # --------------------------------------------------
    # 4. CANDIDATE RANKING EVALUATION
    # --------------------------------------------------

    print("\n========== CANDIDATE RANKING ==========")

    for old_number, expected_new in ground_truth.items():

        if old_number not in old_unmatched_numbers:
            not_tested += 1
            continue

        if expected_new == -1:
            deleted += 1
            continue

        if expected_new not in new_unmatched_numbers:
            unavailable += 1
            continue

        eligible += 1

        candidates = predictions.get(
            old_number, {}
        ).get("candidates", [])

        ranked_candidates = sorted(
            candidates,
            key=lambda item: item["combined_similarity"],
            reverse=True
        )

        ranked_lines = [
            candidate["new_line"]
            for candidate in ranked_candidates
        ]

        rank = None

        if expected_new in ranked_lines:

            rank = ranked_lines.index(expected_new) + 1

            reciprocal_rank += 1 / rank

            if rank == 1:
                top1 += 1

            if rank <= 5:
                top5 += 1

            if rank <= k:
                topk += 1

        print(
            f"Old line {old_number} -> "
            f"Expected {expected_new} | Rank: {rank}"
        )

    # --------------------------------------------------
    # 5. CONFLICT RESOLUTION
    # --------------------------------------------------

    print("\n========== CONFLICT RESOLUTION ==========")

    print("Similarity threshold:", threshold)

    accepted, rejected = resolve_conflicts(
        predictions,
        threshold
    )

    print("Accepted mappings:", len(accepted))
    print("Rejected mappings:", len(rejected))

    for old_number, result in accepted.items():

        print(
            f"Old line {old_number} -> "
            f"New line {result['new_line']} | "
            f"Similarity: {result['similarity']:.4f}"
        )

    # --------------------------------------------------
    # 6. RESOLUTION ACCURACY
    # --------------------------------------------------

    correct_resolutions = 0
    incorrect_resolutions = 0
    unevaluated_resolutions = 0

    for old_number, result in accepted.items():

        expected_new = ground_truth.get(old_number)

        if expected_new is None or expected_new == -1:
            unevaluated_resolutions += 1
            continue

        if expected_new not in new_unmatched_numbers:
            unevaluated_resolutions += 1
            continue

        if expected_new == result["new_line"]:
            correct_resolutions += 1
        else:
            incorrect_resolutions += 1

    # --------------------------------------------------
    # 7. FINAL METRICS
    # --------------------------------------------------

    print("\n========== FINAL SUMMARY ==========")

    print("Unchanged mappings / not tested:", not_tested)
    print("Deleted lines:", deleted)
    print("Targets outside candidate pool:", unavailable)
    print("Eligible mappings:", eligible)

    if eligible > 0:

        print("\nCandidate ranking metrics:")

        print(f"Top-1 accuracy: {top1 / eligible:.2%}")
        print(f"Top-5 accuracy: {top5 / eligible:.2%}")
        print(f"Top-{k} accuracy: {topk / eligible:.2%}")

        print(
            f"MRR: {reciprocal_rank / eligible:.4f}"
        )

        print("\nConflict resolution metrics:")

        print("Correct resolutions:", correct_resolutions)
        print("Incorrect resolutions:", incorrect_resolutions)
        print("Unevaluated resolutions:", unevaluated_resolutions)

        evaluated_resolutions = (
            correct_resolutions + incorrect_resolutions
        )

        if evaluated_resolutions > 0:

            precision = (
                correct_resolutions / evaluated_resolutions
            )

            print(f"Resolution precision: {precision:.2%}")

        else:
            print("Resolution precision: N/A")

    else:
        print("No eligible mappings to evaluate.")

    print("\n====================================")


# --------------------------------------------------
# 8. PROGRAM ENTRY POINT
# --------------------------------------------------

if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Evaluate line matching and conflict resolution."
    )

    parser.add_argument("old_file")
    parser.add_argument("new_file")
    parser.add_argument("xml_file")

    parser.add_argument("--version", default="2")
    parser.add_argument("--k", type=int, default=15)

    parser.add_argument(
        "--threshold",
        type=float,
        default=0.50,
        help="Minimum textual similarity threshold"
    )

    args = parser.parse_args()

    if args.k < 1:
        parser.error("--k must be at least 1")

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
