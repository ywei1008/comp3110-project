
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


def hamming(a, b):
    """Count differing bits between two fingerprints."""

    return (a ^ b).bit_count()


# --------------------------------------------------
# 6. COMBINED SIMILARITY
# --------------------------------------------------

def combined_similarity(content_sim, context_sim):
    """Apply the required 60/40 weighting."""

    return (
        0.6 * content_sim +
        0.4 * context_sim
    )


# --------------------------------------------------
# 7. CANDIDATE GENERATION
# --------------------------------------------------

def generate_candidates(
    old_left,
    new_left,
    old_lines,
    new_lines,
    k=15,
    window=2
):
    """
    Generate up to k candidate matches for every
    unmatched line in the original file.

    old_left and new_left contain:
        (line_number, line_text)

    Returns a dictionary keyed by old line number.
    """

    # --------------------------------------------------
    # STEP 1: PRECOMPUTE NEW LINE FEATURES
    # --------------------------------------------------

    new_features = []

    for new_number, new_text in new_left:

        new_context = get_context(
            new_lines, new_number, window
        )

        new_features.append({
            "line_number": new_number,
            "text": new_text,
            "context": new_context,
            "content_hash": sim_hash(new_text),
            "context_hash": sim_hash(new_context)
        })

    # Fast lookup for context during textual scoring.
    new_context_lookup = {
        item["line_number"]: item["context"]
        for item in new_features
    }

    results = {}

    # --------------------------------------------------
    # STEP 2: PROCESS EVERY UNMATCHED OLD LINE
    # --------------------------------------------------

    for old_number, old_text in old_left:

        old_context = get_context(
            old_lines, old_number, window
        )

        old_content_hash = sim_hash(old_text)
        old_context_hash = sim_hash(old_context)

        candidate_pool = []

        # --------------------------------------------------
        # STEP D: COMBINED HAMMING DISTANCE
        # --------------------------------------------------

        for new_item in new_features:

            content_distance = hamming(
                old_content_hash,
                new_item["content_hash"]
            )

            context_distance = hamming(
                old_context_hash,
                new_item["context_hash"]
            )

            combined_distance = (
                0.6 * content_distance +
                0.4 * context_distance
            ) / BITS

            candidate_pool.append({
                "new_line": new_item["line_number"],
                "new_text": new_item["text"],
                "content_hamming": content_distance,
                "context_hamming": context_distance,
                "combined_hamming": combined_distance
            })

        # --------------------------------------------------
        # STEP H: SELECT TOP K CANDIDATES
        # --------------------------------------------------

        candidate_pool.sort(
            key=lambda item: item["combined_hamming"]
        )

        candidates = candidate_pool[:k]

        # --------------------------------------------------
        # STEPS E, F AND G: TEXTUAL SIMILARITY
        # --------------------------------------------------

        for candidate in candidates:

            new_context = new_context_lookup[
                candidate["new_line"]
            ]

            content_sim = levenshtein_similarity(
                old_text,
                candidate["new_text"]
            )

            context_sim = cosine_similarity(
                old_context,
                new_context
            )

            textual_score = combined_similarity(
                content_sim,
                context_sim
            )

            candidate["content_similarity"] = content_sim
            candidate["context_similarity"] = context_sim
            candidate["combined_similarity"] = textual_score

        # --------------------------------------------------
        # STORE RESULTS
        # --------------------------------------------------

        results[old_number] = {
            "old_text": old_text,
            "candidates": candidates
        }

    return results
