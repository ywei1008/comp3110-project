
from pathlib import Path

from normalization_diff import compare
from candidate_list import generate_candidates
from evaluate_candidates import load_ground_truth

folder = Path("dataset/Amarjot_Test3/eclipseTest")

old_file = folder / "PluginSearchScope_1.java"
new_file = folder / "PluginSearchScope_2.java"
xml_file = folder / "PluginSearchScope.xml"

old_lines = old_file.read_text(encoding="utf-8-sig").splitlines()
new_lines = new_file.read_text(encoding="utf-8-sig").splitlines()

matched, old_left, new_left = compare(
    str(old_file),
    str(new_file)
)

predictions = generate_candidates(
    old_left,
    new_left,
    old_lines,
    new_lines,
    k=15,
    window=2
)

ground_truth = load_ground_truth(str(xml_file), "2")

print("\n========== GROUND TRUTH CANDIDATES ==========")

for old_number, expected_new in ground_truth.items():

    print(f"\nOld line: {old_number}")
    print(f"Expected new line: {expected_new}")

    if expected_new == -1:
        print("Deleted line - no candidate mapping expected.")
        continue

    prediction = predictions.get(old_number)

    if not prediction or not prediction["candidates"]:
        print("No candidates generated.")
        continue

    ranked = sorted(
        prediction["candidates"],
        key=lambda item: item["combined_similarity"],
        reverse=True
    )

    for candidate in ranked[:5]:
        print(
            f"New line: {candidate['new_line']} | "
            f"Similarity: {candidate['combined_similarity']:.4f}"
        )

    actual_rank = next(
        (
            i + 1
            for i, candidate in enumerate(ranked)
            if candidate["new_line"] == expected_new
        ),
        None
    )

    print("Expected candidate rank:", actual_rank)

print("\n============================================")

