
from pathlib import Path
from main import track

# Get the bonus folder
folder = Path(__file__).resolve().parent / "bonus"

# Store the file versions and their commits
versions = [
    ("cd072e7", "version1.js"),
    ("752f2b9", "version2.js"),
    ("8592f58", "version3.ts"),
    ("e5535ad", "version4.ts"),
    ("3f7e0ab", "version5.ts")
]


# Track the buggy line backwards
def trace_bug(fixed_line):
    current_line = fixed_line

    print("Bug-fixing commit:", versions[-1][0])
    print("Fixed line:", current_line)
    print("\nTracking history:")

    for i in range(len(versions) - 1, 0, -1):

        old_commit, old_name = versions[i - 1]
        new_commit, new_name = versions[i]

        old_file = folder / old_name
        new_file = folder / new_name

        # Use the main line tracking algorithm
        mapping = track(old_file, new_file)

        # Find the corresponding line in the old version
        previous_lines = []

        for old_line, new_line in mapping.items():
            if isinstance(new_line, list):
                if current_line in new_line:
                    previous_lines.append(old_line)
            elif new_line == current_line:
                previous_lines.append(old_line)

        # Stop if the previous line cannot be identified
        if len(previous_lines) != 1:
            print("Cannot identify a unique previous line.")
            return None

        previous_line = previous_lines[0]

        print(
            new_name, "Line", current_line,
            "->",
            old_name, "Line", previous_line
        )

        current_line = previous_line

    # Report the earliest tracked commit
    print("\nPotential bug-introducing commit:", versions[0][0])
    print("Original buggy line:", current_line)

    return versions[0][0], current_line


if __name__ == "__main__":
    trace_bug(82)
