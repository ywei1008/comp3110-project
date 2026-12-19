from textual_similarity import content_similarity, levenshtein_distance


def normalized_levenshtein_distance(text1, text2):
    """Return Normalized Levenshtein Distance in [0.0, 1.0]."""
    max_len = max(len(text1), len(text2))
    if max_len == 0:
        return 0.0
    return levenshtein_distance(text1, text2) / max_len


def detect_line_splits(
    unmatched_old_lines,
    new_lines,
    unmatched_new_indices,
    max_span=3,
    min_similarity=0.60,
):
    """
    Detect 1-to-many line splits by merging adjacent unmatched new lines.

    unmatched_old_lines: dict[int, str] mapping 1-based old line -> source text
    new_lines: list[str] (0-based lines from the new file)
    unmatched_new_indices: set[int] or iterable of 1-based new line numbers
    """
    available_new = set(unmatched_new_indices)
    used_new = set()
    split_matches = {}

    for old_line in sorted(unmatched_old_lines):
        old_text = unmatched_old_lines[old_line].strip()
        if not old_text:
            continue

        best_match = None
        starts = sorted(i for i in available_new if i not in used_new)

        for start in starts:
            span = []
            prev_sim = -1.0

            for offset in range(max_span):
                curr = start + offset
                if curr not in available_new or curr in used_new:
                    break
                if span and curr != span[-1] + 1:
                    break

                span.append(curr)
                merged = " ".join(new_lines[idx - 1].strip() for idx in span)
                sim = content_similarity(old_text, merged)

                # Stop extending once adding another line stops improving similarity
                if len(span) > 1 and sim < prev_sim:
                    span.pop()
                    break

                prev_sim = sim
                if len(span) >= 2 and sim >= min_similarity:
                    ld = normalized_levenshtein_distance(old_text, merged)
                    if best_match is None or sim > best_match["similarity"]:
                        best_match = {
                            "new_lines": list(span),
                            "similarity": sim,
                            "ld": ld,
                        }

        if best_match is not None:
            split_matches[old_line] = best_match
            used_new.update(best_match["new_lines"])

    return split_matches


def build_final_line_mapping(total_old_lines, unchanged_map, accepted_map, split_matches=None):
    """
    Build a 1-based old-line mapping dictionary.
    Unmapped or deleted old lines receive -1.
    """
    split_matches = split_matches or {}
    final_map = {}

    for old_line in range(1, total_old_lines + 1):
        if old_line in unchanged_map:
            final_map[old_line] = unchanged_map[old_line]
        elif old_line in accepted_map and "new_line" in accepted_map[old_line]:
            final_map[old_line] = accepted_map[old_line]["new_line"]
        elif old_line in split_matches:
            final_map[old_line] = split_matches[old_line]["new_lines"]
        else:
            final_map[old_line] = -1

    return final_map

