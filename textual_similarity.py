import math
from collections import Counter
from rapidfuzz.distance import Levenshtein

# Find the edit distance between two lines
def levenshtein_distance(text1, text2):
    return Levenshtein.distance(text1, text2)

# Compare the content of two lines
def content_similarity(text1, text2):
    max_length = max(len(text1), len(text2))

    # Check if both lines are empty
    if max_length == 0:
        return 1.0

    distance = levenshtein_distance(text1, text2)

    # Convert the distance to a similarity score
    return 1 - (distance / max_length)

# Compare the context of two lines
def context_similarity(context1, context2):

    # Count the words in each context
    tokens1 = Counter(context1.split())
    tokens2 = Counter(context2.split())

    # Find the common words
    common = tokens1.keys() & tokens2.keys()

    # Calculate the dot product
    dot_product = sum(
        tokens1[word] * tokens2[word]
        for word in common
    )

    # Calculate the length of each vector
    norm1 = math.sqrt(sum(v ** 2 for v in tokens1.values()))
    norm2 = math.sqrt(sum(v ** 2 for v in tokens2.values()))

    # Avoid division by zero
    if norm1 == 0 or norm2 == 0:
        return 0.0

     # Calculate cosine similarity
    return min(1.0, dot_product / (norm1 * norm2))

# Combine content and context similarity
def combined_similarity(text1, text2, context1, context2):
    content = content_similarity(text1, text2)
    context = context_similarity(context1, context2)

     # Use 60% content and 40% context
    return 0.6 * content + 0.4 * context

# Get the lines around the selected line
def get_context(lines, line_number, window=4):

    # Convert the line number to an index
    index = line_number - 1

    # Find the start and end of the context
    start = max(0, index - window)
    end = min(len(lines), index + window + 1)

    # Get the lines before and after
    before = lines[start:index]
    after = lines[index + 1:end]

    # Join the context lines
    return " ".join(before + after)

# Test the functions with a simple example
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

    # Get the context of line 2
    old_context = get_context(old_lines, 2)
    new_context = get_context(new_lines, 2)

    # Print the similarity scores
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
