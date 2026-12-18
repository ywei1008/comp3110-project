import math
from collections import Counter

def levenshtein_distance(text1, text2):
    m = len(text1)
    n = len(text2)

    # Create the distance matrix
    dp = [[0] * (n + 1) for _ in range(m + 1)]

    # Initialize the first row and column
    for i in range(m + 1):
        dp[i][0] = i

    for j in range(n + 1):
        dp[0][j] = j

    # Calculate the minimum edit distance
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if text1[i - 1] == text2[j - 1]:
                cost = 0
            else:
                cost = 1

            dp[i][j] = min(
                dp[i - 1][j] + 1,
                dp[i][j - 1] + 1,
                dp[i - 1][j - 1] + cost
            )

    return dp[m][n]

def content_similarity(text1, text2):
    max_length = max(len(text1), len(text2))

    if max_length == 0:
        return 1.0

    distance = levenshtein_distance(text1, text2)

    return 1 - (distance / max_length)

def context_similarity(context1, context2):
    tokens1 = Counter(context1.split())
    tokens2 = Counter(context2.split())

    common = tokens1.keys() & tokens2.keys()

    dot_product = sum(
        tokens1[word] * tokens2[word]
        for word in common
    )

    norm1 = math.sqrt(sum(v ** 2 for v in tokens1.values()))
    norm2 = math.sqrt(sum(v ** 2 for v in tokens2.values()))

    if norm1 == 0 or norm2 == 0:
        return 0.0

    return min(1.0, dot_product / (norm1 * norm2))

def combined_similarity(text1, text2, context1, context2):
    content = content_similarity(text1, text2)
    context = context_similarity(context1, context2)

    return 0.6 * content + 0.4 * context

def get_context(lines, line_number, window=2):
    index = line_number - 1

    start = max(0, index - window)
    end = min(len(lines), index + window + 1)

    before = lines[start:index]
    after = lines[index + 1:end]

    return " ".join(before + after)

if __name__ == "__main__":
    old_lines = [
        "total = 0",
        "count = 5",
        "print(total)"
    ]

    new_lines = [
        "total = 0",
        "count = 10",
        "print(total)"
    ]

    old_context = get_context(old_lines, 2)
    new_context = get_context(new_lines, 2)

    print("Content:", content_similarity(
        old_lines[1], new_lines[1]
    ))

    print("Context:", context_similarity(
        old_context, new_context
    ))

    print("Combined:", combined_similarity(
        old_lines[1], new_lines[1],
        old_context, new_context
    ))
