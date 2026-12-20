
import hashlib
import re
import math
from collections import Counter

BITS = 64


# --------------------------------------------------
# 1. TEXT NORMALIZATION AND TOKENIZATION
# --------------------------------------------------

def normalize_text(text):
    """Remove unnecessary whitespace without changing case."""
    return " ".join(text.split())


def tokenize(text):
    """Split text into word tokens."""
    return re.findall(r"\w+", text)


# --------------------------------------------------
# 2. LEVENSHTEIN SIMILARITY
# --------------------------------------------------

def levenshtein_distance(a, b):
    """Calculate minimum edit distance between two strings."""

    if len(a) < len(b):
        a, b = b, a

    previous = list(range(len(b) + 1))

    for i, char_a in enumerate(a, start=1):
        current = [i]

        for j, char_b in enumerate(b, start=1):

            insertion = current[j - 1] + 1
            deletion = previous[j] + 1
            substitution = previous[j - 1] + (char_a != char_b)

            current.append(
                min(insertion, deletion, substitution)
            )

        previous = current

    return previous[-1]


def levenshtein_similarity(a, b):
    """Return normalized similarity between 0 and 1."""

    a = normalize_text(a)
    b = normalize_text(b)

    if not a and not b:
        return 1.0

    maximum_length = max(len(a), len(b))

    distance = levenshtein_distance(a, b)

    return 1 - (distance / maximum_length)


# --------------------------------------------------
# 3. CONTEXT EXTRACTION
# --------------------------------------------------

def get_context(lines, line_number, window=2):
    """
    Extract surrounding lines before and after
    the target line. Uses 1-based line numbering.
    """

    index = line_number - 1

    start = max(0, index - window)
    end = min(len(lines), index + window + 1)

    context = (
        lines[start:index] +
        lines[index + 1:end]
    )

    return " ".join(
        normalize_text(line) for line in context
    )


# --------------------------------------------------
# 4. COSINE SIMILARITY
# --------------------------------------------------

def cosine_similarity(text1, text2):
    """Calculate cosine similarity using word frequencies."""

    words1 = Counter(tokenize(text1))
    words2 = Counter(tokenize(text2))

    if not words1 and not words2:
        return 1.0

    if not words1 or not words2:
        return 0.0

    common_words = set(words1) & set(words2)

    dot_product = sum(
        words1[word] * words2[word]
        for word in common_words
    )

    magnitude1 = math.sqrt(
        sum(value ** 2 for value in words1.values())
    )

    magnitude2 = math.sqrt(
        sum(value ** 2 for value in words2.values())
    )

    return dot_product / (magnitude1 * magnitude2)


# --------------------------------------------------
# 5. SIMHASH AND HAMMING DISTANCE
# --------------------------------------------------

def hash_token(token):
    """Generate a deterministic 64-bit hash."""

    return int(
        hashlib.md5(token.encode("utf-8")).hexdigest(),
        16
    ) & ((1 << BITS) - 1)


def sim_hash(text):
    """Generate a 64-bit SimHash fingerprint."""

    totals = [0] * BITS

    for token in tokenize(text):

        hashed = hash_token(token)

        for i in range(BITS):

            if (hashed >> i) & 1:
                totals[i] += 1
            else:
                totals[i] -= 1

    fingerprint = 0

    for i in range(BITS):

        if totals[i] > 0:
            fingerprint |= (1 << i)

    return fingerprint

if __name__ == "__main__":
    #just some testing
    old = "if is_ipv4_address(ip):"                      # old 652
    new = "if is_ipv4_address(parsed.hostname):"         # new 733
    other = "DEFAULT_PORTS = {'http': 80, 'https': 443}" # new 42, unrelated

    print("similar:  ", hamming(sim_hash(old), sim_hash(new)))
    print("unrelated:", hamming(sim_hash(old), sim_hash(other)))

   # Zahraa's part (candidate generation)
from textual_similarity import combined_similarity, get_context


def generate_candidates(old_left, new_left, old_lines, new_lines, k=15, window=2):
    """Rank unmatched new lines with SimHash (top k), then score with textual_similarity."""
    # Precompute SimHash + context once per unmatched new line so we
    # don't recompute them inside the outer loop over old_left.
    new_entries = []
    for new_no, new_text in new_left:
        new_entries.append({
            "new_line": new_no,
            "text": new_text,
            "simhash": sim_hash(new_text),
            "context": get_context(new_lines, new_no, window=window),
            "ctx_simhash": sim_hash(get_context(new_lines, new_no, window=window))
        })

    predictions = {}

    # Process each unmatched old line independently.
    for old_no, old_text in old_left:
        old_fp = sim_hash(old_text)
        old_ctx = get_context(old_lines, old_no, window=window)
        old_ctx_fp = sim_hash(old_ctx)

        # Fast stage: keep only the top k new lines with the fewest differing
        # SimHash bits (smaller Hamming distance = closer fingerprint).
        top_k = sorted(
            new_entries,
            key=lambda item: 0.6 * hamming(old_fp, item["simhash"])
                             + 0.4 * hamming(old_ctx_fp, item["ctx_simhash"])
        )[:k]

        # Accurate stage: score the top-k shortlist with textual + context
        # similarity (matching the key name evaluate_candidates.py expects).
        scored = []
        for item in top_k:
            score = combined_similarity(
                old_text,
                item["text"],
                old_ctx,
                item["context"],
            )
            scored.append({
                "new_line": item["new_line"],
                "combined_similarity": score,
            })

        # Sort highest similarity first so index 0 is the strongest candidate.
        scored.sort(key=lambda c: c["combined_similarity"], reverse=True)

        # Store in the exact dictionary shape resolve_conflicts() reads.
        predictions[old_no] = {"candidates": scored}

    return predictions