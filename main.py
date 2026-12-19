import argparse

from normalization_diff import compare
from candidate_list import generate_candidates
from evaluate_candidates import resolve_conflicts
from split_detector import detect_line_splits, detect_line_merges, build_final_line_mapping

def read_lines(path):
    #open files, read
    with open(path, encoding="utf-8-sig") as f:
        return [line.strip() for line in f.readlines()]

def track(old_file, new_file, k=15, threshold=0.50, window=2):
    #run full pipeline and return {old_line: new_line or [new_lines] or -1}
    old_lines = read_lines(old_file)
    new_lines = read_lines(new_file)

    #step 1-2: normalize + diff -> unchanged lines and leftovers
    matched, old_left, new_left = compare(old_file, new_file)
    unchanged_map = dict(matched)

    #step 3: candidate list (simhash top-k, then textual + context similarity)
    predictions = generate_candidates(
        old_left, new_left, old_lines, new_lines, k=k, window=window
    )

    #step 4: resolve conflicts (one new line per old line, above threshold)
    accepted, _rejected = resolve_conflicts(predictions, threshold)

    #step 5: line merges, using only lines nothing has claimed yet
    used_new = {entry["new_line"] for entry in accepted.values()}
    still_old = {
        number: text for number, text in old_left if number not in accepted
    }
    still_new = {number for number, _ in new_left if number not in used_new}
    merges = detect_line_merges(still_old, new_lines, still_new)

    accepted.update(merges)
    #merged lines count as accepted mappings from here on
    for old_line, entry in merges.items():
        still_old.pop(old_line, None)
        still_new.discard(entry["new_line"])

    #step 6: line splits (1 old -> many new) on whatever is still left
    splits = detect_line_splits(still_old, new_lines, still_new)

    return build_final_line_mapping(
        len(old_lines), unchanged_map, accepted, splits
    )

def format_target(target):
    #split line maps to several new lines: print them as 20,21,22
    if isinstance(target, list):
        return ",".join(str(n) for n in target)
    return str(target)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Track lines across two file versions.")
    parser.add_argument("old_file")
    parser.add_argument("new_file")
    parser.add_argument("--k", type=int, default=15)
    parser.add_argument("--threshold", type=float, default=0.50)
    args = parser.parse_args()

    mapping = track(args.old_file, args.new_file, k=args.k, threshold=args.threshold)

    print("Old file line  New file line")
    for old_line in sorted(mapping):
        print(old_line, format_target(mapping[old_line]))