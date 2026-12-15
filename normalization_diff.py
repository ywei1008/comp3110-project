import difflib
import sys


# Compare the old and new files
def compare(file1, file2):
    # Open and read the old file
    with open(file1, encoding="utf-8-sig") as f:
        old = f.readlines()

    # Open and read the new file
    with open(file2, encoding="utf-8-sig") as f:
        new = f.readlines()

    # Remove spaces and indentation at the beginning and end
    old_lines = [line.strip() for line in old]
    new_lines = [line.strip() for line in new]

    # Compare lines to find unchanged, removed, and added lines
    diff = difflib.ndiff(old_lines, new_lines)

    matched = []     # Lines that match in both files
    old_left = []    # Unmatched lines from the old file
    new_left = []    # Unmatched lines from the new file

    # Track the line numbers
    old_number = 0
    new_number = 0

    # Check each line in the comparison
    for line in diff:
        # Two spaces mean the line is unchanged
        if line.startswith("  "):
            old_number += 1
            new_number += 1
            matched.append((old_number, new_number))

        # Minus sign means the old line is unmatched
        elif line.startswith("- "):
            old_number += 1
            old_left.append((old_number, line[2:]))

        # Plus sign means the new line is unmatched
        elif line.startswith("+ "):
            new_number += 1
            new_left.append((new_number, line[2:]))

    # Return the results for candidate generation
    return matched, old_left, new_left


# Run the program using two file paths
if __name__ == "__main__":
    matched, old_left, new_left = compare(
        sys.argv[1], sys.argv[2]
    )

    # Show unchanged mappings
    print("Unchanged line mappings:")
    for old_line, new_line in matched:
        print(old_line, ">", new_line)

    # Show unmatched old lines
    print("\nOld lines that do not match:")
    print(old_left)

    # Show unmatched new lines
    print("\nNew lines that do not match:")
    print(new_left)