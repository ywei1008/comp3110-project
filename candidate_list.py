import hashlib
import re

BITS=64

def tokenize(text):
    #split line into separate word tokens
    return re.findall(r'\w+', text)

def hash_token(token):
    #turn token into 64-bit num (same result every run)
    return int(hashlib.md5(token.encode()).hexdigest(), 16) & ((1 << BITS) - 1)

def hamming(a, b):
    #count how many bits differ between fingerprints a & b
    return bin(a ^ b).count("1")    # a ^ b = XOR; marks differing bits

def sim_hash(text):
    totals = [0] * BITS  #one vote counter per bit position

    for token in tokenize(text):
        h = hash_token(token)   #hash the token
        for i in range(BITS):
            if (h >> i) & 1 == 1: #if bit i of h is 1
                totals[i] += 1
            else:                 #if bit i of h is 0
                totals[i] -= 1

    fingerprint = 0
    for i in range(BITS):
        if totals[i] > 0:
            fingerprint |= (1 << i) #set bit i of fingerprint to 1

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