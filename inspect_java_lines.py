
from pathlib import Path

folder = Path("dataset/Amarjot_Test3/eclipseTest")

old_file = folder / "PluginSearchScope_1.java"
new_file = folder / "PluginSearchScope_2.java"

old_lines = old_file.read_text(encoding="utf-8-sig").splitlines()
new_lines = new_file.read_text(encoding="utf-8-sig").splitlines()

mappings = {
    69: 63,
    73: 65,
    74: 65,
    76: 66,
}

def show_context(lines, line_number, label):
    print(f"\n--- {label}: line {line_number} ---")

    start = max(1, line_number - 3)
    end = min(len(lines), line_number + 3)

    for number in range(start, end + 1):
        marker = ">>" if number == line_number else "  "
        print(f"{marker} {number}: {lines[number - 1]}")

for old_number, new_number in mappings.items():
    print("\n" + "=" * 60)
    show_context(old_lines, old_number, "OLD")

    show_context(new_lines, new_number, "EXPECTED NEW")

print("\nInspection complete.")
